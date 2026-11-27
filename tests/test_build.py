import hashlib, json, struct, tempfile, unittest, zipfile, lzma, bz2
from pathlib import Path
from unittest.mock import patch
import build
from scripts import payload

def varint(n):
    b=bytearray()
    while n>127:
        b.append((n&127)|128);n>>=7
    b.append(n);return bytes(b)
def integer(n,v):return varint(n<<3)+varint(v)
def blob(n,v):return varint(n<<3|2)+varint(len(v))+v
def sha(x):return hashlib.sha256(x).hexdigest()

class PatchTests(unittest.TestCase):
    def test_binary_insert_delete(self):
        a=b"abcdef";b=b"aXYdef!"
        spec={"input_sha256":sha(a),"output_sha256":sha(b),"edits":[[1,2,"5859"],[6,0,"21"]]}
        self.assertEqual(build.apply_binary(a,spec),b)
        with self.assertRaises(ValueError):build.apply_binary(b,spec)
    def test_donor_manifest(self):
        refs=build.source_refs()
        self.assertEqual(len(refs),69)
        self.assertEqual(list(build.SOURCES["roms"]),["november"])
        for p,h in refs.items():
            self.assertEqual(len(h),64)
            self.assertFalse(Path(p).is_absolute())
        for cfg in build.SOURCES["files"].values():
            if "patch" in cfg:
                s=build.read_json(build.ROOT/cfg["patch"])
                self.assertEqual(s["input_sha256"],cfg["source"]["sha256"])
                self.assertEqual(s["output_sha256"],cfg["output_sha256"])
    def test_all_dex_reference_hashes(self):
        for cfg in build.SOURCES["apks"].values():
            for n,p in cfg["patches"].items():
                s=build.read_json(build.ROOT/p["path"])
                self.assertEqual(s["output_sha256"],cfg["entries"][n])
                if p["kind"]=="smali":
                    self.assertEqual(s["output_sha256"],s["reference_sha256"])
                    for edit in s["files"]:
                        self.assertNotIn("edits",edit)
                        diff=build.ROOT/edit["patch"]
                        self.assertEqual(diff.suffix,".patch")
                        self.assertTrue(diff.read_text(encoding="utf8").startswith(
                            "--- a/"+edit["path"]+"\n+++ b/"+edit["path"]+"\n"))

class PayloadTests(unittest.TestCase):
    def test_full_payload_and_corruption(self):
        block=4096
        chunks=[b"A"*block,b"B"*block,b"C"*block,bytes(block)]
        codecs=[lambda x:x,bz2.compress,lzma.compress,None]
        data=bytearray();ops=b""
        for i,(typ,raw,encode) in enumerate(zip([0,1,8,6],chunks,codecs)):
            op=integer(1,typ)+blob(6,integer(1,i)+integer(2,1))
            if encode:
                packed=encode(raw)
                op+=integer(2,len(data))+integer(3,len(packed))+blob(8,hashlib.sha256(packed).digest());data+=packed
            ops+=blob(8,op)
        expected=b"".join(chunks)
        part=blob(1,b"vendor")+blob(7,integer(1,len(expected))+blob(2,hashlib.sha256(expected).digest()))+ops
        manifest=integer(3,block)+blob(13,part)
        content=struct.pack(">4sQQI",b"CrAU",2,len(manifest),0)+manifest+data
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);rom=r/"test.zip"
            with zipfile.ZipFile(rom,"w") as z:z.writestr("payload.bin",content)
            with patch.object(payload,"MANIFEST_SHA",sha(manifest)):
                out=payload.extract_images(rom,r/"work",{"vendor"})
                self.assertEqual(out["vendor"].read_bytes(),expected)
                damaged=bytearray(content);damaged[-1]^=1
                (r/"work"/"payload.bin").write_bytes(damaged);out["vendor"].unlink()
                with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                    payload.extract_images(rom,r/"work",{"vendor"})
            with self.assertRaisesRegex(ValueError,"manifest SHA-256 mismatch"):
                payload.extract_images(rom,r/"work",{"vendor"})

if __name__=="__main__":unittest.main()
