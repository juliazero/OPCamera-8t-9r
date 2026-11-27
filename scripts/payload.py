"""Extract the pinned full OTA payload without root, mounts or donor APK tools."""
from pathlib import Path
import bz2, hashlib, lzma, struct, zipfile, shutil
MANIFEST_SHA = "32c6ccfc9b167e8fba7504497c7ce6840c94f2583dcb2b190f72e2a30fc94041"
PARTS = {"product", "system", "vendor", "odm"}

def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def varint(data, i):
    v = 0
    for shift in range(0, 70, 7):
        x = data[i]; i += 1
        v |= (x & 127) << shift
        if x < 128:
            return v, i
    raise ValueError("Invalid protobuf varint")

def fields(data):
    i = 0
    while i < len(data):
        t, i = varint(data, i)
        n, wire = t >> 3, t & 7
        if wire == 0:
            x, i = varint(data, i)
        elif wire == 2:
            length, i = varint(data, i)
            x = data[i:i+length]; i += length
        elif wire in (1, 5):
            length = 8 if wire == 1 else 4
            x = data[i:i+length]; i += length
        else:
            raise ValueError("Unsupported protobuf wire type")
        if i > len(data):
            raise ValueError("Truncated protobuf")
        yield n, x

def extract_images(rom, work, needed):
    work.mkdir(parents=True, exist_ok=True)
    # Copy payload.bin only; never extract arbitrary paths from the ROM ZIP.
    payload = work / "payload.bin"
    if not payload.exists():
        tmp = payload.with_suffix(".partial")
        with zipfile.ZipFile(rom) as z, z.open("payload.bin") as r, tmp.open("wb") as w:
            shutil.copyfileobj(r, w, length=4*1024*1024)
        tmp.replace(payload)
    with payload.open("rb") as f:
        magic, version, length, siglen = struct.unpack(">4sQQI", f.read(24))
        if magic != b"CrAU" or version != 2 or length > 16*1024*1024:
            raise ValueError("Expected a full version-2 Android OTA payload")
        manifest = f.read(length)
        if hashlib.sha256(manifest).hexdigest() != MANIFEST_SHA:
            raise ValueError("Wrong donor ROM: payload manifest SHA-256 mismatch")
        start = 24 + length + siglen
        parsed = list(fields(manifest))
        block = dict(parsed)[3]
        found = set()
        for k, p in parsed:
            if k != 13:
                continue
            info = dict(fields(p))
            name = info[1].decode()
            if name not in needed:
                continue
            found.add(name)
            size, expected = (dict(fields(info[7]))[j] for j in (1, 2))
            out = work / (name + ".img")
            if out.is_file() and out.stat().st_size == size and digest(out) == expected.hex():
                continue
            tmp = out.with_suffix(".partial")
            print("Extracting partition", name, flush=True)
            with tmp.open("wb") as w:
                w.truncate(size)
                for k, op in fields(p):
                    if k != 8:
                        continue
                    a = dict(fields(op)); typ = a[1]
                    extents = [dict(fields(x)) for k, x in fields(op) if k == 6]
                    total = sum(e[2] * block for e in extents)
                    if typ in (6, 7):
                        data = bytes(total)
                    else:
                        f.seek(start + a[2]); raw = f.read(a[3])
                        if len(raw) != a[3] or hashlib.sha256(raw).digest() != a[8]:
                            raise ValueError("Payload operation checksum mismatch")
                        decode = {0: lambda x: x, 1: bz2.decompress, 8: lzma.decompress}.get(typ)
                        if decode is None:
                            raise ValueError("Unsupported incremental/OTA operation " + str(typ))
                        data = decode(raw)
                    if len(data) != total:
                        raise ValueError("Unexpected decompressed operation size")
                    pos = 0
                    for ex in extents:
                        off, count = ex[1]*block, ex[2]*block
                        if off + count > size:
                            raise ValueError("Extent outside partition")
                        w.seek(off); w.write(data[pos:pos+count]); pos += count
            if digest(tmp) != expected.hex():
                raise ValueError("Partition SHA-256 mismatch: " + name)
            tmp.replace(out)
        if found != set(needed):
            raise ValueError("Missing partition(s): " + str(set(needed)-found))
    return {name: work/(name+".img") for name in needed}

class Ext4:
    """Read only extent-based regular files from the pinned ext4 images."""
    def __init__(self, path):
        self.f = Path(path).open("rb")
        s = self.read(1024, 1024)
        u = lambda o: struct.unpack_from("<I", s, o)[0]
        h = lambda o: struct.unpack_from("<H", s, o)[0]
        if h(56) != 0xef53:
            raise ValueError("Not ext4")
        self.bs = 1024 << u(24)
        self.ipg, self.isize, self.ds = u(40), h(88), max(32,h(254))
        self.gdt = (2 if self.bs == 1024 else 1)*self.bs
    def close(self):
        self.f.close()
    def read(self, off, count):
        self.f.seek(off)
        b = self.f.read(count)
        if len(b) != count:
            raise ValueError("Truncated ext4 image")
        return b
    def inode(self, n):
        group, i = divmod(n-1,self.ipg)
        d = self.read(self.gdt+group*self.ds,self.ds)
        table = struct.unpack_from("<I",d,8)[0] + ((struct.unpack_from("<I",d,40)[0]<<32) if self.ds>=64 else 0)
        return self.read(table*self.bs+i*self.isize,self.isize)
    def extents(self,b,level=0):
        magic,num,cap,depth=struct.unpack_from("<HHHH",b)
        if magic!=0xf30a or depth>5 or level>5 or num>cap or 12+num*12>len(b):
            raise ValueError("Invalid ext4 extent tree")
        out=[]
        for i in range(num):
            d=b[12+i*12:24+i*12]
            if depth:
                l,lo,hi,_=struct.unpack("<IIHH",d)
                out+=self.extents(self.read(((hi<<32)|lo)*self.bs,self.bs),level+1)
            else:
                l,n,hi,lo=struct.unpack("<IHHI",d)
                if n>32768:
                    continue
                out.append((l*self.bs,((hi<<32)|lo)*self.bs,n*self.bs))
        return out
    def data(self,n):
        b=self.inode(n)
        size=struct.unpack_from("<I",b,4)[0]+(struct.unpack_from("<I",b,108)[0]<<32)
        out=bytearray(size)
        for l,off,length in self.extents(b[40:100]):
            if l<size:
                out[l:min(size,l+length)]=self.read(off,min(length,size-l))
        return bytes(out)
    def resolve(self,path):
        n=2
        for part in path.strip("/").split("/"):
            b=self.data(n);i=0;found=None
            while i+8<=len(b):
                ino,rec,nl,typ=struct.unpack_from("<IHBB",b,i)
                if rec<8 or i+rec>len(b):
                    break
                name=b[i+8:i+8+nl].decode("utf8",errors="replace")
                i+=rec
                if ino and name==part:
                    found=ino;break
            if found is None:
                raise FileNotFoundError(path)
            n=found
        mode=struct.unpack_from("<H",self.inode(n),0)[0]
        if mode & 0xf000 != 0x8000:
            raise ValueError("Expected a regular donor file: "+path)
        return n
    def extract(self,path,out):
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(self.data(self.resolve(path)))

