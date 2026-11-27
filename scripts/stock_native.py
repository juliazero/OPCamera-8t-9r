"""Exact stock-to-donor binary compatibility deltas, no embedded blob files."""
import hashlib
from pathlib import Path
import argparse

import build

ROOT = build.ROOT


def apply_delta(source, spec):
    if hashlib.sha256(source).hexdigest() != spec["input_sha256"]:
        raise ValueError("Stock binary preimage mismatch")
    out = bytearray()
    for op in spec["operations"]:
        if op[0] == "copy":
            off, length = op[1:]
            if not 0 <= off < off+length <= len(source):
                raise ValueError("Invalid copy operation")
            data = source[off:off+length]
        elif op[0] == "literal":
            data = bytes.fromhex(op[1])
        elif op[0] == "fill":
            byte,length = op[1:]
            if not 0 <= byte <= 255 or not 0 < length <= spec["output_size"]:
                raise ValueError("Invalid fill operation")
            data = bytes([byte])*length
        else:
            raise ValueError("Unknown delta operation")
        if len(out)+len(data)>spec["output_size"]:
            raise ValueError("Delta exceeds expected output size")
        out.extend(data)
    if len(out)!=spec["output_size"] or hashlib.sha256(out).hexdigest()!=spec["output_sha256"]:
        raise ValueError("Stock binary delta output mismatch")
    return bytes(out)


def reconstruct(stock, output):
    spec = build.read_json(ROOT/"oxygenos-sources.json")
    count = 0
    for row in spec["files"]:
        if row.get("generated_config"):
            data = (ROOT/row["generated_config"]).read_bytes()
        elif row.get("match") or row.get("compat_patch"):
            source = stock/row["stock_path"]
            data = source.read_bytes()
            if hashlib.sha256(data).hexdigest()!=row["sha256"]:
                raise ValueError("Stock input mismatch: "+row["stock_path"])
            if row.get("compat_patch"):
                data = apply_delta(data,build.read_json(ROOT/row["compat_patch"]))
        else:
            continue
        if hashlib.sha256(data).hexdigest()!=row["derp_sha256"]:
            raise ValueError("Unexpected reconstructed input: "+row["source"])
        dest = output/row["source"]
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        count += 1
        print("Verified",row["source"],flush=True)
    print(f"Reconstructed {count} exact donor inputs from stock. Not a complete build.",flush=True)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock",type=Path)
    parser.add_argument("--output",type=Path,default=ROOT/".work"/"oxygenos-reconstructed")
    args = parser.parse_args()
    reconstruct(args.stock,args.output)


if __name__=="__main__":
    main()
