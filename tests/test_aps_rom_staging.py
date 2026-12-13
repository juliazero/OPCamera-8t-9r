from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "module"
SHELL = shutil.which("sh")
if not SHELL:
    git = shutil.which("git")
    if git:
        SHELL = next((str(p/"usr/bin/sh.exe") for p in Path(git).resolve().parents
                      if (p/"usr/bin/sh.exe").is_file()), None)

class MountManifestTests(unittest.TestCase):
    def test_all_sphal_dependencies_are_staged(self):
        sphal = (MODULE/"sphal-paths.txt").read_text().splitlines()
        rom = {"/"+l for l in (MODULE/"rom-required-files.txt").read_text().splitlines()}
        bundled = {"/"+l.split()[0] for l in (MODULE/"blob-allowed-hashes.txt").read_text().splitlines()}
        self.assertEqual(len(sphal), len(set(sphal)))
        self.assertFalse(rom & bundled)
        self.assertFalse(set(sphal) - rom - bundled)

    def test_no_late_mount_repair_or_false_working_status(self):
        boot = (MODULE/"boot-status.sh").read_text(encoding="utf8")
        self.assertFalse((MODULE/"apply-labels.sh").exists())
        self.assertNotIn("apply-labels.sh", boot)
        self.assertNotIn("aps-compat.log", boot)
        self.assertNotIn("check_sphal_view", boot)
        self.assertNotIn("mount --bind", boot)
        self.assertNotIn("chcon ", boot)
        self.assertNotIn("apply-labels.sh", (MODULE/"customize.sh").read_text("utf8"))
        self.assertIn("capture not exercised", boot)
        self.assertNotIn("Mounted - verify camera capture", boot)
        self.assertIn("status '[✓] Working'", boot)
        self.assertIn("status '[✗] Not working.", boot)
        self.assertIn("status '[?] Checking...'", boot)
        self.assertNotIn("lshal list", boot)
        self.assertNotIn("/proc/$pid/root", boot)
        self.assertIn("service check media.camera", boot)
        self.assertIn("WARN: Native mount not confirmed", boot)
        self.assertIn("Mount check inconclusive", boot)
        self.assertIn("Staged checksum mismatch", boot)
        self.assertNotIn("am start", boot)
        self.assertNotIn("input tap", boot)

@unittest.skipUnless(SHELL, "POSIX shell required")
class ApsStageTests(unittest.TestCase):
    def test_stage_rom_specific_sphal_dependencies(self):
        script = (MODULE/"check-rom-files.sh").read_text("utf8")
        start = script.index('while IFS= read -r path; do')
        stop = script.index('  sh "${0%/*}/stage-aac-profiles.sh"', start)
        stage = script[start:stop] + "\nfi\n"
        for mode in ("crdroid", "derpfest", "missing", "empty", "collision"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                original = root/"original"
                mod = root/"module"
                mod.mkdir()
                paths = ("vendor/lib64/vendor.qti.hardware.camera.postproc@1.0.so",
                         "vendor/lib64/libcamxstatscore.so")
                content = ("ROM-specific bytes:" + mode).encode()
                for path in paths:
                    f = original/path
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(content)
                listing = root/"files.txt"
                listing.write_text("\n".join(paths)+"\n", "ascii", newline="\n")
                (mod/"sphal-paths.txt").write_text("/"+paths[0]+"\n", "ascii", newline="\n")
                dest = mod/"system"/paths[0]
                if mode == "missing":
                    (original/paths[0]).unlink()
                if mode == "empty":
                    (original/paths[0]).write_bytes(b"")
                if mode == "collision":
                    dest.parent.mkdir(parents=True)
                    dest.write_bytes(b"existing")
                result = subprocess.run([SHELL, "-c", 'set -eu\nLIST=$1; BASE=$2\n'+stage,
                                         "test", listing.as_posix(), original.as_posix(), mod.as_posix()],
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode == 0, mode in ("crdroid", "derpfest"), result.stdout+result.stderr)
                self.assertFalse((mod/"system"/paths[1]).exists())
                if mode in ("crdroid", "derpfest"):
                    self.assertEqual(dest.read_bytes(), content)
                if mode == "collision":
                    self.assertEqual(dest.read_bytes(), b"existing")

    def test_no_fixed_rom_hashes_at_install_or_boot(self):
        for name in ("check-rom-files.sh", "customize.sh", "boot-status.sh"):
            source = (MODULE/name).read_text("utf8")
            self.assertNotIn("rom-required-hashes", source)
        source = (MODULE/"check-rom-files.sh").read_text("utf8")
        self.assertNotIn("sha256sum", source)
        self.assertIn('cmp -s "$BASE/$path" "$dest"', source)

if __name__ == "__main__":
    unittest.main()
