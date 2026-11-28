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
            [SHELL, SCRIPT.as_posix(), self.root.as_posix()], capture_output=True, text=True,
        )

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
        original.write_text("id="+OLD, encoding="utf8")
        result = self.migrate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((active / "disable").is_file())
        self.assertTrue((pending / "disable").is_file())
        self.assertFalse((current / "disable").exists())
        self.assertFalse((unrelated / "disable").exists())
        self.assertEqual(original.read_text(encoding="utf8"), "id="+OLD)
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
