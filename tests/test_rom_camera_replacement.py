"""Exercise installer and boot logic without an Android device."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / "module"
SHELL = shutil.which("sh")
if not SHELL and os.name == "nt":
    git = shutil.which("git")
    if git:
        for parent in Path(git).resolve().parents:
            candidate = parent / "usr/bin/sh.exe"
            if candidate.is_file():
                SHELL = str(candidate)
                break


@unittest.skipUnless(SHELL, "POSIX shell required")
class ModuleCompatibilityTests(unittest.TestCase):
    def run_shell(self, script, *args):
        return subprocess.run(
            [SHELL, "-c", script, "test", *args], capture_output=True, text=True, timeout=15
        )

    def test_rom_camera_replacement(self):
        # Keep logical Android paths intact; redirect only file accesses into a fixture.
        check = (MODULE / "check-camera-package.sh").read_text("utf8")
        check = check.replace(
            "PREVIOUS=/data/adb/modules/opcamera_8t_9r", 'PREVIOUS="$FIXTURE/previous"'
        )
        check = check.replace('"${effective_dest%/*}"/*.apk', '"$FIXTURE${dest%/*}"/*.apk')
        check = check.replace('"${active%/*}"/*.apk', '"$FIXTURE${active%/*}"/*.apk')
        check = check.replace('[ -f "$active" ]', '[ -f "$FIXTURE$active" ]')
        check = check.replace('[ ! -L "${active%/*}" ]', '[ ! -L "$FIXTURE${active%/*}" ]')
        check = check.replace(
            'cmp -s "$PREVIOUS$dest" "$active"', 'cmp -s "$PREVIOUS$dest" "$FIXTURE$active"'
        )
        check = check.replace('[ "$apk" = "$active" ]', '[ "${apk#$FIXTURE}" = "$active" ]')
        check = check.replace('"package:$apk"', '"package:${apk#$FIXTURE}"')
        harness = r"""
FIXTURE=$1; MODPATH=$FIXTURE/staging; CAM=$2; SVC=$3; PIC=$4
ui_print() { printf '%s\n' "$*"; }
pm() {
    case "$*" in *com.oneplus.camera.pictureprocessing) p=$PIC; pkg=com.oneplus.camera.pictureprocessing ;; *com.oneplus.camera.service) p=$SVC; pkg=com.oneplus.camera.service ;; *) p=$CAM; pkg=com.oneplus.camera ;; esac
    [ -n "$p" ] || return 0
    case "$1" in list) printf 'package:%s=%s\n' "$p" "$pkg" ;; path) printf 'package:%s\n' "$p" ;; esac
}
. "$FIXTURE/check.sh" || exit 1
printf 'REPLACE=%s\n' "$REPLACE"
"""
        canonical = "/product/priv-app/OnePlusCamera/OnePlusCamera.apk"
        service = "/product/priv-app/OnePlusCameraService/OnePlusCameraService.apk"
        evo = "/system_ext/priv-app/OnePlusCamera/OnePlusCamera.apk"
        evo_service = "/system/priv-app/OnePlusCameraService/OnePlusCameraService.apk"
        for cam, svc, expected, extra in [
            ("", "", [], None),
            (
                evo,
                evo_service,
                [
                    "/system/system_ext/priv-app/OnePlusCamera",
                    "/system/priv-app/OnePlusCameraService",
                ],
                None,
            ),
            (
                "/product/app/CustomCam/Camera.apk",
                "/vendor/app/CustomSvc/Service.apk",
                ["/system/product/app/CustomCam", "/system/vendor/app/CustomSvc"],
                None,
            ),
            (
                canonical,
                service,
                [
                    "/system/product/priv-app/OnePlusCamera",
                    "/system/product/priv-app/OnePlusCameraService",
                ],
                None,
            ),
            ("/data/app/old/base.apk", "", None, None),
            ("/odm/app/Camera/Camera.apk", "", None, None),
            ("/system/app/Camera.apk", "", None, None),
            (evo, "", None, "/system_ext/priv-app/OnePlusCamera/Other.apk"),
        ]:
            with self.subTest(cam=cam, svc=svc, extra=extra), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                (root / "staging").mkdir()
                (root / "check.sh").write_text(check, "utf8")
                for path in (cam, svc, extra):
                    if path:
                        f = root / path.lstrip("/")
                        f.parent.mkdir(parents=True, exist_ok=True)
                        f.write_bytes(b"apk")
                result = self.run_shell(harness, root.as_posix(), cam, svc, "")
                self.assertEqual(
                    result.returncode == 0, expected is not None, result.stdout + result.stderr
                )
                if expected is not None:
                    self.assertEqual(
                        (root / "staging/rom-camera-replacements.txt").read_text().splitlines(),
                        expected,
                    )
        for pic, expected in [
            (
                "/system_ext/priv-app/Processing/CameraProcessing.apk",
                ["/system/system_ext/priv-app/Processing"],
            ),
            ("/data/app/pic/base.apk", None),
        ]:
            with self.subTest(pic=pic), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                (root / "staging").mkdir()
                (root / "check.sh").write_text(check, "utf8")
                f = root / pic.lstrip("/")
                f.parent.mkdir(parents=True)
                f.write_bytes(b"apk")
                result = self.run_shell(harness, root.as_posix(), "", "", pic)
                self.assertEqual(
                    result.returncode == 0, expected is not None, result.stdout + result.stderr
                )
                if expected is not None:
                    self.assertEqual(
                        (root / "staging/rom-camera-replacements.txt").read_text().splitlines(),
                        expected,
                    )
        # Upgrading our mounted packages retains previously staged .replace markers.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "staging").mkdir()
            (root / "check.sh").write_text(check, "utf8")
            pic = "/product/priv-app/OnePlusCameraPicProcService/OnePlusCameraPicProcService.apk"
            for path in (canonical, service, pic):
                for prefix in ("", "previous"):
                    f = root / prefix / ("system" + path if prefix else path).lstrip("/")
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(b"own")
            mask = "/system/system_ext/priv-app/OnePlusCamera"
            marker = root / "previous" / mask.lstrip("/") / ".replace"
            marker.parent.mkdir(parents=True)
            marker.touch()
            (root / "previous/rom-camera-replacements.txt").write_text(mask + "\n", newline="\n")
            for manager in ("magisk", "apatch", "kernelsu"):
                (root / "previous/root-manager").write_text(manager + "\n", newline="\n")
                if manager != "magisk":
                    marker.unlink(missing_ok=True)
                result = self.run_shell(harness, root.as_posix(), canonical, service, pic)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(
                    (root / "staging/rom-camera-replacements.txt").read_text().splitlines(), [mask]
                )

    def test_picproc_detection(self):
        check = (MODULE / "check-camera-package.sh").read_text("utf8")
        self.assertIn(
            "check_package com.oneplus.camera.pictureprocessing /system/product/priv-app/OnePlusCameraPicProcService/OnePlusCameraPicProcService.apk",
            check,
        )
        self.assertNotIn("pm uninstall", check)
        self.assertNotIn("pm clear", check)
