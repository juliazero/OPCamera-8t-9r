"""Rebuild the camera DEX files from the official OxygenOS APK."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile

from scripts import toolchain as tc, unified_diff

ROOT = Path(__file__).resolve().parents[1]
CAMERA = "system/product/priv-app/OnePlusCamera/OnePlusCamera.apk"


def checked(data, expected, message):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(message)
    return data


def apply_stage(smali, meta, patch_root):
    for e in meta["files"]:
        path = (smali / e["path"]).resolve()
        diff = (ROOT / e["patch"]).resolve()
        if not path.is_relative_to(smali.resolve()) or not diff.is_relative_to(patch_root):
            raise ValueError("Invalid patch path")
        is_new = e.get("new", False)
        if path.exists() == is_new:
            raise ValueError("Unexpected class presence: " + e["path"])
        original = "" if is_new else path.read_text(encoding="utf8")
        checked(original.encode(), e["input_sha256"], "Class preimage mismatch: " + e["path"])
        result = unified_diff.apply(original, diff.read_text(encoding="utf8"), e["path"])
        checked(result.encode(), e["output_sha256"], "Class output mismatch: " + e["path"])
        path.write_text(result, encoding="utf8", newline="\n")


def rebuild(apk, out, tools, cfg):
    checked(apk.read_bytes(), cfg["sha256"], "Unexpected stock APK")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stock-dex-") as directory, zipfile.ZipFile(apk) as z:
        work = Path(directory)
        for dex in ("classes.dex", "classes2.dex"):
            stages = cfg["patches"][dex]
            bridge = json.loads((ROOT / stages["bridge"]).read_text(encoding="utf8"))
            port = json.loads((ROOT / stages["port"]).read_text(encoding="utf8"))
            if bridge["intermediate_reference_sha256"] != port["input_sha256"]:
                raise ValueError("Bridge and port metadata do not agree")
            data = checked(z.read(dex), bridge["input_sha256"], "Unexpected stock DEX")
            original = work / dex
            original.write_bytes(data)
            smali = work / (dex + "-smali")
            tc.run(
                tools["java"],
                "-cp",
                tools["smali"],
                "com.android.tools.smali.baksmali.Main",
                "disassemble",
                original,
                "-o",
                smali,
            )
            # Apply both stages before assembly to retain the verified DEX layout.
            apply_stage(smali, bridge, (ROOT / "patches" / "oxygenos").resolve())
            apply_stage(smali, port, (ROOT / "patches" / "smali").resolve())
            assembled = work / (dex + ".patched")
            tc.run(
                tools["java"],
                "-cp",
                tools["smali"],
                "com.android.tools.smali.smali.Main",
                "assemble",
                smali,
                "-o",
                assembled,
            )
            result = checked(
                assembled.read_bytes(),
                cfg["entries"][dex],
                "Final DEX differs from stable reference",
            )
            (out / dex).write_bytes(result)
            print("Verified", dex, cfg["entries"][dex], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / ".work" / "oxygenos-dex")
    parser.add_argument("--jdk", type=Path)
    parser.add_argument("--jadx", type=Path)
    parser.add_argument("--sdk", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    tc.OFFLINE = args.offline
    tools = tc.bootstrap(args.jdk, args.jadx, args.sdk, False)
    apks = json.loads((ROOT / "oxygenos-apks.json").read_text(encoding="utf8"))
    rebuild(args.apk, args.output, tools, apks[CAMERA])


if __name__ == "__main__":
    main()
