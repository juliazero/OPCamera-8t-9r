import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from scripts import release

MODULE = release.ROOT / "module"
SCRIPT = MODULE / "migrate-module-id.sh"
OLD = "opcamera_derp17_allinone"
NEW = "opcamera_8t_9r"
SHELL = shutil.which("sh")
if not SHELL and os.name == "nt":
    git_shell = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git/bin/sh.exe"
    if git_shell.is_file():
        SHELL = str(git_shell)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def module(self, location, name):
        directory = self.root / location / name
        directory.mkdir(parents=True)
        return directory

    def migrate(self):
        return subprocess.run(
            [SHELL, SCRIPT.as_posix(), self.root.as_posix()],
            capture_output=True,
            text=True,
        )

    @unittest.skipUnless(SHELL, "A POSIX shell is needed to exercise manager detection")
    def test_metamodule_reminder_does_not_block_installation(self):
        installer = (MODULE / "customize.sh").read_text(encoding="utf8")
        start = installer.index('if [ "$KSU" = true ]; then')
        end = installer.index("# Verify the extracted ZIP", start)
        detection = installer[start:end]
        self.assertNotIn("/data/adb/metamodule", detection)
        self.assertNotIn("metamount.sh", detection)
        harness = (
            'abort() { printf "%s\\n" "$*"; exit 1; }\n'
            'ui_print() { printf "%s\\n" "$*"; }\n'
            "APATCH=$1; KSU=$2; MAGISK_VER_CODE=$3; HYBRID_MOUNT=false\n"
            "MODPATH=$4; device=kebab\n"
        )
        for flags, manager in [
            (("true", "false", ""), "apatch"),
            (("false", "true", ""), "kernelsu"),
            (("true", "true", ""), "kernelsu"),
            (("true", "true", "31000"), "kernelsu"),
            (("false", "false", "31000"), "magisk"),
        ]:
            with self.subTest(manager=manager):
                result = subprocess.run(
                    [
                        SHELL,
                        "-c",
                        harness + detection + '\nprintf "manager=%s\\n" "$manager"\n',
                        "test",
                        *flags,
                        MODULE.as_posix(),
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertIn("manager=" + manager, result.stdout)
                self.assertEqual(
                    "Metamodule required (APatch / KernelSU)." in result.stdout, manager != "magisk"
                )
        result = subprocess.run(
            [
                SHELL,
                "-c",
                harness + detection + '\nprintf "manager=%s\\n" "$manager"\n',
                "test",
                "false",
                "false",
                "",
                MODULE.as_posix(),
            ],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unsupported root manager", result.stdout)

    @unittest.skipUnless(SHELL, "A POSIX shell is needed to exercise blob checks")
    def test_replacement_payload_validation(self):
        import hashlib

        installer = (MODULE / "customize.sh").read_text(encoding="utf8")
        start = installer.index("# Verify the extracted ZIP")
        end = installer.index("# Removed duplicates", start)
        block = installer[start:end]
        harness = 'abort() { printf "%s\n" "$*"; exit 1; }\nMODPATH=$1\n'
        paths = [
            "vendor/lib64/hw/camera.qcom.so",
            "vendor/lib64/camera/components/com.oneplus.node.preview_nv.so",
            "vendor/lib/rfsa/adsp/libhta_dsp_skel.so",
            "odm/lib64/hta_lib/libhta_hexagon_runtime.so",
            "vendor/lib64/libarcsoft_mfsr_frt.so",
        ]
        for path in paths:
            target = self.root / "system" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            data = path.encode()
            target.write_bytes(data)
        manifest = self.root / "SHA256SUMS.txt"
        native = self.root / "payload-sha256.txt"
        native.write_text(
            "".join(f"{p} {hashlib.sha256(p.encode()).hexdigest()}\n" for p in paths),
            encoding="ascii",
        )
        apk = self.root / "Camera.apk"
        apk.write_bytes(b"apk")
        manifest.write_text(
            "".join(
                f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(self.root).as_posix()}\n"
                for f in [native, apk, *(self.root / "system" / p for p in paths)]
            ),
            encoding="ascii",
            newline="\n",
        )

        def run():
            return subprocess.run(
                [SHELL, "-c", harness + block, "test", self.root.as_posix()],
                capture_output=True,
                text=True,
            )

        result = run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for path in paths:
            target = self.root / "system" / path
            target.write_bytes(b"corrupt")
            self.assertNotEqual(run().returncode, 0)
            target.unlink()
            self.assertNotEqual(run().returncode, 0)
            target.write_bytes(path.encode())
        result = run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        apk.write_bytes(b"corrupt")
        self.assertNotEqual(run().returncode, 0)
        apk.write_bytes(b"apk")
        result = run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn('sha256sum "/$path"', block)
        self.assertIn("Required ROM files missing or unreadable", installer)

    @unittest.skipUnless(SHELL, "A POSIX shell is needed to exercise project ID detection")
    def test_camera_project_id(self):
        installer = (MODULE / "customize.sh").read_text(encoding="utf8")
        start = installer.index("valid_project_id() {")
        end = installer.index('set_perm_recursive "$MODPATH"', start)
        block = installer[start:end].replace(
            "/vendor/etc/camera/projectname 2>/dev/null", "$ROMFILE 2>/dev/null"
        )
        block = block.replace("$ROMFILE 2>/dev/null", '"$ROMFILE" 2>/dev/null')
        mod = self.root / "module"
        dest = mod / "system/vendor/etc/camera/projectname"
        dest.parent.mkdir(parents=True)
        rom = self.root / "rom_projectname"
        harness = (
            "MODPATH=$1; ROMFILE=$2; BOOT_ID=$3; FALLBACK=$4\n"
            'getprop() { case "$1" in ro.boot.prjname) printf "%s" "$BOOT_ID" ;; ro.boot.project_name) printf "%s" "$FALLBACK" ;; esac; }\n'
            'ui_print() { printf "%s\\n" "$*"; }\n'
            'abort() { printf "%s\\n" "$*"; exit 1; }\n'
        )
        for existing, boot, fallback, expected in [
            ("19805", "19999", "", "19805"),
            ("", "19805", "", "19805"),
            ("bad", "", "20801", "20801"),
            ("", "abcde", "", None),
            ("", "123456", "", None),
        ]:
            with self.subTest(existing=existing, boot=boot, fallback=fallback):
                rom.write_text(existing, encoding="ascii")
                dest.unlink(missing_ok=True)
                res = subprocess.run(
                    [
                        SHELL,
                        "-c",
                        harness + block,
                        "test",
                        mod.as_posix(),
                        rom.as_posix(),
                        boot,
                        fallback,
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
                if expected is None:
                    self.assertFalse(dest.exists())
                else:
                    self.assertEqual(dest.read_bytes(), expected.encode("ascii"))

    def test_module_id_and_install_hook(self):
        self.assertEqual(release.read_metadata()["id"], NEW)
        installer = (MODULE / "customize.sh").read_text(encoding="utf8")
        call = installer.index('sh "$MODPATH/migrate-module-id.sh" /data/adb || abort')
        self.assertGreater(call, installer.rindex("set_perm "))
        self.assertLess(call, installer.index('ui_print "- Installation complete. Reboot."'))

    @unittest.skipUnless(SHELL, "A POSIX shell is needed to exercise the installer script")
    def test_disables_installed_and_pending_copies(self):
        active = self.module("modules", OLD)
        pending = self.module("modules_update", OLD)
        current = self.module("modules_update", NEW)
        unrelated = self.module("modules", "other")
        original = active / "module.prop"
        original.write_text("id=" + OLD, encoding="utf8")
        result = self.migrate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((active / "disable").is_file())
        self.assertTrue((pending / "disable").is_file())
        self.assertFalse((current / "disable").exists())
        self.assertFalse((unrelated / "disable").exists())
        self.assertEqual(original.read_text(encoding="utf8"), "id=" + OLD)
        self.assertEqual(self.migrate().stdout, "")

    @unittest.skipUnless(SHELL, "A POSIX shell is needed to exercise the installer script")
    def test_fresh_removed_and_already_disabled_modules(self):
        self.assertEqual(self.migrate().returncode, 0)
        self.assertEqual(list(self.root.iterdir()), [])
        active = self.module("modules", OLD)
        pending = self.module("modules_update", OLD)
        (active / "remove").touch()
        (pending / "disable").write_text("original", encoding="utf8")
        self.assertEqual(self.migrate().returncode, 0)
        self.assertFalse((active / "disable").exists())
        self.assertEqual((pending / "disable").read_text(encoding="utf8"), "original")

    @unittest.skipUnless(SHELL, "A POSIX shell is needed to exercise the installer script")
    def test_failed_pending_write_restores_installed_state(self):
        active = self.module("modules", OLD)
        pending = self.module("modules_update", OLD)
        (pending / "disable").mkdir()
        self.assertNotEqual(self.migrate().returncode, 0)
        self.assertFalse((active / "disable").exists())
        self.assertTrue((pending / "disable").is_dir())
