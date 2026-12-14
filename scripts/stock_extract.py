"""Extract the required files from the pinned OxygenOS OTA.

Uses pinned OTA metadata, verified operations and a sparse EROFS image.
Extracted files must match the pinned per-file SHA-256.
"""

import argparse
import bisect
import bz2
import collections
import concurrent.futures
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile

from scripts.payload import fields

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "oxygenos-sources.json").read_text(encoding="utf8"))
APKS = json.loads((ROOT / "oxygenos-apks.json").read_text(encoding="utf8"))
EXTENT = re.compile(
    r"^\s*\d+:\s*(\d+)\.\.\s*(\d+)\s*\|\s*(\d+)\s*:\s*(\d+)\.\.\s*(\d+)\s*\|\s*(\d+)", re.M
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class HttpRange(io.RawIOBase):
    def __init__(self, url, size):
        self.url = url
        self.size = size
        self.pos = self.transferred = 0
        self.lock = threading.Lock()

    def get(self, offset, length):
        check(0 <= offset < offset + length <= self.size, "Range outside OTA")
        req = urllib.request.Request(
            self.url,
            headers={
                "Range": f"bytes={offset}-{offset+length-1}",
                "Accept-Encoding": "identity",
                "User-Agent": "OPCamera-stock/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            check(r.status == 206, "Server refused HTTP Range")
            check(
                r.headers.get("Content-Range") == f"bytes {offset}-{offset+length-1}/{self.size}",
                "Incorrect Content-Range",
            )
            data = r.read(length + 1)
        check(len(data) == length, "Truncated range")
        with self.lock:
            self.transferred += len(data)
        return data

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (self.pos if whence == 1 else self.size if whence == 2 else 0)
        check(self.pos >= 0, "Negative ZIP offset")
        return self.pos

    def read(self, length=-1):
        length = self.size - self.pos if length < 0 else min(length, self.size - self.pos)
        if length <= 0:
            return b""
        data = self.get(self.pos, length)
        self.pos += length
        return data


class LocalRange(io.FileIO):
    def __init__(self, path, size):
        super().__init__(path, "rb")
        self.size = size
        if os.fstat(self.fileno()).st_size != size:
            self.close()
            raise ValueError("Unexpected local OTA ZIP size")
        self.lock = threading.Lock()

    def get(self, offset, length):
        check(0 <= offset < offset + length <= self.size, "Range outside OTA")
        with self.lock:
            self.seek(offset)
            data = self.read(length)
        check(len(data) == length, "Truncated local OTA range")
        return data


class OTA:
    def __init__(self, cache, source):
        self.cache = cache
        self.source = source
        with zipfile.ZipFile(source) as z:
            check("payload.bin" in z.namelist(), "Missing payload.bin in OTA ZIP")
            p = z.getinfo("payload.bin")
            check(p.compress_type == zipfile.ZIP_STORED, "Compressed payload.bin unsupported")
            h = source.get(p.header_offset, 30)
            check(h[:4] == b"PK\x03\x04", "Invalid local ZIP header")
            nl, xl = struct.unpack_from("<HH", h, 26)
            base = p.header_offset + 30 + nl + xl
            magic, version, length, siglen = struct.unpack(">4sQQI", source.get(base, 24))
            check(
                magic == b"CrAU"
                and version == 2
                and 0 < length < 16 * 1024 * 1024
                and 24 + length + siglen <= p.file_size,
                "Unsupported OTA format",
            )
            manifest = source.get(base + 24, length)
            check(digest(manifest) == SPEC["manifest_sha256"], "Unexpected OTA manifest")
            self.start = base + 24 + length + siglen
            self.end = base + p.file_size
        self.block = dict(fields(manifest))[3]
        self.parts = {dict(fields(v))[1].decode(): v for k, v in fields(manifest) if k == 13}


class Partition:
    def __init__(self, ota, name, image):
        self.ota, self.name, self.image = ota, name, image
        self.cache = collections.OrderedDict()
        self.written = set()
        self.rawdir = ota.cache / name
        if isinstance(ota.source, HttpRange):
            self.rawdir.mkdir(parents=True, exist_ok=True)
        info = dict(fields(ota.parts[name]))
        self.size = dict(fields(info[7]))[1]
        image.touch()
        if os.name == "nt":
            subprocess.run(
                ["fsutil", "sparse", "setflag", str(image)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        self.f = image.open("r+b")
        self.f.truncate(self.size)
        self.ops = []
        for k, op in fields(ota.parts[name]):
            if k != 8:
                continue
            a = dict(fields(op))
            check(a[1] in (0, 1, 6, 7, 8), "Incremental operation unsupported")
            ext = [dict(fields(v)) for key, v in fields(op) if key == 6]
            total = sum(e[2] * ota.block for e in ext)
            at = 0
            for e in ext:
                start, length = e[1] * ota.block, e[2] * ota.block
                check(0 <= start < start + length <= self.size, "Invalid OTA extent")
                self.ops.append((start, start + length, a, at, total))
                at += length
        self.ops.sort(key=lambda x: x[0])
        self.starts = [o[0] for o in self.ops]

    def close(self):
        self.f.close()

    def raw(self, a):
        off, size = a[2], a[3]
        check(0 <= off < off + size <= self.ota.end - self.ota.start, "Operation outside payload")
        if isinstance(self.ota.source, LocalRange):
            data = self.ota.source.get(self.ota.start + off, size)
            check(hashlib.sha256(data).digest() == a[8], "OTA operation checksum mismatch")
            return data
        p = self.rawdir / f"{off}-{size}.bin"
        if p.exists():
            data = p.read_bytes()
        else:
            data = self.ota.source.get(self.ota.start + off, size)
            check(hashlib.sha256(data).digest() == a[8], "OTA operation checksum mismatch")
            tmp = p.with_suffix(".partial")
            tmp.write_bytes(data)
            tmp.replace(p)
        check(
            len(data) == size and hashlib.sha256(data).digest() == a[8],
            "Cached operation checksum mismatch",
        )
        return data

    def load(self, o):
        start, end, a, at, total = o
        if a[1] in (6, 7):
            data = bytes(total)
        else:
            key = a[2], a[3]
            if key not in self.cache:
                data = {0: lambda x: x, 1: bz2.decompress, 8: lzma.decompress}[a[1]](self.raw(a))
                check(len(data) == total, "Operation decoded size mismatch")
                self.cache[key] = data
                if len(self.cache) > 24:
                    self.cache.popitem(last=False)
            self.cache.move_to_end(key)
            data = self.cache[key]
        if (start, end) not in self.written:
            self.f.seek(start)
            self.f.write(data[at : at + end - start])
            self.written.add((start, end))
        return data

    def intersect(self, offset, length):
        check(0 <= offset <= offset + length <= self.size, "Read outside partition")
        while length:
            i = bisect.bisect_right(self.starts, offset) - 1
            check(i >= 0, "Unmapped partition range")
            o = self.ops[i]
            check(offset < o[1], "Partition extent gap")
            n = min(length, o[1] - offset)
            yield o, offset, n
            offset += n
            length -= n

    def read(self, offset, length):
        out = bytearray()
        for o, off, n in self.intersect(offset, length):
            at = o[3] + off - o[0]
            out.extend(self.load(o)[at : at + n])
        return bytes(out)

    def materialize(self, ranges):
        jobs = {}
        for start, length in ranges:
            for o, _, _ in self.intersect(start, length):
                a = o[2]
                if a[1] not in (6, 7) and not (self.rawdir / f"{a[2]}-{a[3]}.bin").exists():
                    jobs[a[2]] = a
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            list(ex.map(self.raw, jobs.values()))
        for start, length in ranges:
            for o, _, _ in self.intersect(start, length):
                self.load(o)
        self.f.flush()


class Erofs:
    def __init__(self, part, dump):
        self.p, self.dump = part, dump
        s = part.read(1024, 128)
        check(struct.unpack_from("<I", s)[0] == 0xE0F5E1E2, "Not EROFS")
        self.bs = 1 << s[12]
        self.root = struct.unpack_from("<H", s, 14)[0]
        self.meta = struct.unpack_from("<I", s, 40)[0] * self.bs

    def inode(self, nid):
        at = self.meta + nid * 32
        b = self.p.read(at, 64)
        fmt, xc, mode = struct.unpack_from("<HHH", b)
        ext, layout = fmt & 1, (fmt >> 1) & 7
        size = struct.unpack_from("<Q" if ext else "<I", b, 8)[0]
        blk = struct.unpack_from("<I", b, 16)[0]
        inline = at + (64 if ext else 32) + (12 + 4 * (xc - 1) if xc else 0)
        return mode, layout, size, blk, inline

    def flat(self, nid):
        mode, layout, size, blk, inline = self.inode(nid)
        check(layout in (0, 2), "Unsupported directory/flat-file layout")
        full = size if layout == 0 else size // self.bs * self.bs
        self.p.materialize([(blk * self.bs, full)] if full else [])
        data = self.p.read(blk * self.bs, full) if full else b""
        return data + (self.p.read(inline, size - full) if full < size else b"")

    def directory(self, nid):
        data = self.flat(nid)
        for pos in range(0, len(data), self.bs):
            block = data[pos : pos + self.bs]
            end = struct.unpack_from("<H", block, 8)[0]
            check(end % 12 == 0 and 0 < end <= len(block), "Invalid EROFS directory")
            for i in range(0, end, 12):
                n, no, typ, _ = struct.unpack_from("<QHBB", block, i)
                last = struct.unpack_from("<H", block, i + 20)[0] if i + 12 < end else len(block)
                check(end <= no < last <= len(block), "Invalid EROFS directory name")
                yield block[no:last].rstrip(b"\0").decode(), n, typ

    def resolve(self, path):
        n = self.root
        for component in path.split("/"):
            check(component not in ("", ".", ".."), "Invalid stock path")
            matches = [i for name, i, t in self.directory(n) if name == component]
            if not matches:
                raise FileNotFoundError(path)
            check(len(matches) == 1, "Ambiguous EROFS path")
            n = matches[0]
        return n

    def invoke_dump(self, *args):
        command = [str(self.dump), *args, str(self.p.image)]
        for attempt in range(3):
            try:
                return subprocess.check_output(command, stderr=subprocess.PIPE)
            except subprocess.CalledProcessError as exc:
                # Some Windows launches transiently fail before dump.erofs runs.
                if os.name != "nt" or exc.returncode != 0xC0000142 or attempt == 2:
                    raise
                time.sleep(0.2)

    def extract(self, path, expected_size):
        nid = self.resolve(path)
        mode, layout, size, blk, inline = self.inode(nid)
        check(mode & 0xF000 == 0x8000 and size == expected_size, "Unexpected stock file")
        if layout in (0, 2):
            return self.flat(nid)
        check(layout in (1, 3), "Unsupported compressed EROFS layout")
        self.p.materialize([(inline, min(2 * 1024 * 1024, ((size + 4095) // 4096) * 8 + 8192))])
        report = self.invoke_dump("-e", "--nid=" + str(nid)).decode("utf8", errors="replace")
        ranges = []
        logical = 0
        for match in EXTENT.finditer(report):
            a, b, n, c, d, l = map(int, match.groups())
            check(
                a == logical and b - a == n and d - c == l and l > 0, "Invalid EROFS extent report"
            )
            logical = b
            ranges.append((c, d))
        check(logical == size, "Incomplete EROFS extent report")
        merged = []
        for a, b in sorted(ranges):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        self.p.materialize([(a, b - a) for a, b in merged])
        return self.invoke_dump("--cat", "--nid=" + str(nid))


def stock_rows():
    native = [row for row in SPEC["files"] if "stock_path" in row]
    assets = [asset for apk in APKS.values() for asset in apk["add"].values()]
    by_path = {}
    for row in (*native, *APKS.values(), *assets):
        path = row["stock_path"]
        previous = by_path.setdefault(path, row)
        check(
            (row["size"], row["sha256"]) == (previous["size"], previous["sha256"]),
            "Conflicting stock input metadata: " + path,
        )
    return list(by_path.values())


def extract_all(rows, ota, out, dump):
    ota.cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sparse-", dir=ota.cache) as tmp:
        partitions = {}
        try:
            for row in rows:
                path = row["stock_path"]
                dest = out / path
                if dest.exists():
                    check(
                        digest(dest.read_bytes()) == row["sha256"],
                        "Existing stock file mismatch: " + path,
                    )
                    continue
                part, rel = path.split("/", 1)
                if part not in partitions:
                    p = Partition(ota, part, Path(tmp) / (part + ".img"))
                    partitions[part] = Erofs(p, dump)
                data = partitions[part].extract(rel, row["size"])
                check(
                    len(data) == row["size"] and digest(data) == row["sha256"],
                    "Stock hash mismatch: " + path,
                )
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                print("Verified", path, flush=True)
        finally:
            for fs in partitions.values():
                fs.p.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--erofs", type=Path, required=True, help="Path to dump.erofs (tested 1.9.4)"
    )
    parser.add_argument("--cache", type=Path, default=ROOT / ".work" / "oos603")
    parser.add_argument("--output", type=Path, default=ROOT / ".work" / "oxygenos-files")
    parser.add_argument("--only", action="append", help="Select stock path substring (repeatable)")
    parser.add_argument("--local-zip", type=Path, help="Read the official OTA from a local ZIP")
    args = parser.parse_args()
    rows = [
        r for r in stock_rows() if (not args.only or any(s in r["stock_path"] for s in args.only))
    ]
    check(rows, "No matching files")
    source = (
        LocalRange(args.local_zip, SPEC["zip_size"])
        if args.local_zip
        else HttpRange(SPEC["url"], SPEC["zip_size"])
    )
    with source:
        extract_all(
            rows, OTA(args.cache.resolve(), source), args.output.resolve(), args.erofs.resolve()
        )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as e:
        print("Stock extraction failed:", e, file=sys.stderr)
        sys.exit(1)
