"""Regression checks for module manifests, mount diagnostics and APS setup."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from scripts import release
from scripts.stock_extract import SPEC

MODULE = release.ROOT / "module"
SHELL = shutil.which("sh")


class ModuleIntegrityTests(unittest.TestCase):
    def test_manifest_coverage(self):
        rows = [line.split() for line in (MODULE / "payload-sha256.txt").read_text().splitlines()]
        expected = {
            r["destination"].removeprefix("system/"): r["output_sha256"]
            for r in SPEC["files"]
            if r["destination"].startswith(("system/vendor/", "system/odm/"))
        }
        self.assertEqual(len(rows), len(expected))
        self.assertTrue(all(len(row) == 2 for row in rows))
        self.assertEqual(dict(rows), expected)
        rom = (MODULE / "rom-required-files.txt").read_text().splitlines()
        labels = (MODULE / "sphal-paths.txt").read_text().splitlines()
        self.assertEqual(len(rom), len(set(rom)))
        self.assertEqual(len(labels), len(set(labels)))
        self.assertFalse(set(rom) & expected.keys())
        self.assertTrue(
            all(p.startswith("/") and p[1:] in set(rom) | expected.keys() for p in labels)
        )
        self.assertNotIn("sha256sum", (MODULE / "check-rom-files.sh").read_text())
        self.assertNotIn("cmp -s", (MODULE / "check-rom-files.sh").read_text())

    @unittest.skipUnless(SHELL, "POSIX shell required")
    def test_rom_aps_staging(self):
        script = (MODULE / "check-rom-files.sh").read_text(encoding="utf8")
        start = script.index(
            "  while IFS= read -r path; do", script.index("# Stage only ROM-provided APS")
        )
        end = script.index('  sh "${0%/*}/stage-aac-profiles.sh"', start)
        block = script[start:end]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rom, mod = root / "rom", root / "module"
            paths = [
                "vendor/lib64/libPolarrRender.so",
                "odm/lib64/libfastov_dsp.so",
                "vendor/lib64/nonaps.so",
            ]
            for i, name in enumerate(paths):
                f = rom / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(f"different ROM bytes {i}".encode())
            mod.mkdir()
            manifest = mod / "rom-required-files.txt"
            manifest.write_bytes(("\n".join(paths) + "\n").encode())
            (mod / "sphal-paths.txt").write_bytes(("/" + "\n/".join(paths[:2]) + "\n").encode())
            result = subprocess.run(
                [
                    SHELL,
                    "-c",
                    "set -eu; BASE=$1; LIST=$2\n" + block,
                    "test",
                    rom.as_posix(),
                    manifest.as_posix(),
                    mod.as_posix(),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for name in paths[:2]:
                self.assertEqual((mod / "system" / name).read_bytes(), (rom / name).read_bytes())
            self.assertFalse((mod / "system" / paths[2]).exists())

    def test_metadata_and_status_text(self):
        meta = release.read_metadata()
        self.assertEqual(
            meta["updateJson"],
            "https://raw.githubusercontent.com/juliazero/OPCamera-8t-9r/main/module/update.json",
        )
        self.assertEqual(meta["author"], "juliazero")
        self.assertEqual(meta["name"], "OPCamera v" + meta["version"])
        feed = json.loads(release.UPDATE_FEED.read_text())
        self.assertEqual(
            feed,
            release.update_data(
                {**meta, "version": feed["version"], "versionCode": str(feed["versionCode"])}
            ),
        )
        status = (MODULE / "boot-status.sh").read_text(encoding="utf8")
        for value in ("[?] Checking...", "[\u2713] Working", "[\u2717] Not working"):
            self.assertIn(value, status)
        diff = (
            release.ROOT / "patches/smali/OnePlusCamera/classes/camera-startup-activity.patch"
        ).read_text(encoding="utf8")
        self.assertIn("Zg\u0142o\u015b problem na GitHubie", diff)
        self.assertIn("Nie uda\u0142o si\u0119 uruchomi\u0107 aparatu", diff)
        self.assertNotIn("Zg?o?", diff)

    @unittest.skipUnless(SHELL, "POSIX shell required")
    def test_aps_label_setup(self):
        # Execute the real label loop with fixture paths and mocked chcon/mount.
        original = (MODULE / "apply-labels.sh").read_text(encoding="utf8")
        start = original.index("} | while IFS= read -r p; do") + 4
        block = original[start:]
        block = block.replace(
            '  [ -f "$p" ]', '  original_path="$p"\n  p="$ROM$p"\n  [ -f "$p" ]', 1
        )
        block = (
            block.replace('staged="$MODDIR/system$p"', 'staged="$MODDIR/system$original_path"')
            .replace('case "$p" in /odm/*)', 'case "$original_path" in /odm/*)')
            .replace("${p#/odm/}", "${original_path#/odm/}")
            .replace("${p#/}", "${original_path#/}")
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mod, rom = root / "module", root / "rom"
            paths = [
                "/vendor/lib64/libAlgoProcess.so",
                "/vendor/lib64/vendor.qti.hardware.camera.postproc@1.0.so",
                "/odm/lib64/hta_lib/libhta_hexagon_runtime.so",
                "/vendor/lib64/mismatch.so",
            ]
            for i, path in enumerate(paths):
                f = rom / path[1:]
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(f"rom{i}".encode())
                if i != 1:
                    staged = mod / ("odm-files/" + path[5:] if i == 2 else "system" + path)
                    staged.parent.mkdir(parents=True, exist_ok=True)
                    staged.write_bytes(b"different" if i == 3 else f.read_bytes())
            (mod / "root-manager").write_bytes(b"magisk\n")
            (mod / "sphal-paths.txt").write_bytes(("\n".join(paths) + "\n").encode())
            harness = """MODDIR=$1; ROM=$2; CACHE=$MODDIR/cache; LOG=$MODDIR/log
ls() { printf '%s\\n' vendor_file; }
chcon() { printf 'LABEL %s\\n' "$2" >> "$MODDIR/calls"; }
mount() { printf 'MOUNT %s\\n' "$3" >> "$MODDIR/calls"; }
"""
            result = subprocess.run(
                [
                    SHELL,
                    "-c",
                    harness + 'cat "$MODDIR/sphal-paths.txt" | ' + block,
                    "test",
                    mod.as_posix(),
                    rom.as_posix(),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            calls = (mod / "calls").read_text()
            for path in paths[:3]:
                self.assertIn(path, calls)
                self.assertEqual(
                    (mod / "cache" / path[1:]).read_bytes(), (rom / path[1:]).read_bytes()
                )
            self.assertNotIn("mismatch.so", calls)
            self.assertIn("MOUNT_MISMATCH", (mod / "log").read_text())
            self.assertFalse((mod / "system" / paths[1][1:]).exists())
