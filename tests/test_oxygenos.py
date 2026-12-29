import hashlib
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import build
from scripts.stock_native import apply_delta
from scripts.stock_extract import APKS, SPEC, HttpRange, LocalRange, OTA, Partition, stock_rows


class OxygenosTests(unittest.TestCase):
    def test_source_manifest_and_patch_hashes(self):
        rows = SPEC["files"]
        for row in rows:
            digest = row.get("sha256")
            if "generated_config" in row:
                digest = build.sha((build.ROOT / row["generated_config"]).read_bytes())
            for stage in row.get("patches", []):
                meta = build.read_json(build.ROOT / stage["path"])
                self.assertEqual(meta["input_sha256"], digest, row["destination"])
                digest = meta["output_sha256"]
            self.assertEqual(row["output_sha256"], digest, row["destination"])
        files = {r["destination"]: r["output_sha256"] for r in rows}
        self.assertEqual(len(stock_rows()), 82)
        for line in (build.ROOT / "module/payload-sha256.txt").read_text().splitlines():
            path, digest, *_ = line.split()
            self.assertEqual(files["system/" + path], digest)

    def test_front_portrait_uses_unmodified_stock_license(self):
        path = "vendor/etc/camera/license_release.lic"
        row = next(r for r in SPEC["files"] if r.get("stock_path") == path)
        self.assertEqual(row["destination"], "system/" + path)
        self.assertEqual(row["size"], 2110)
        self.assertEqual(row["sha256"], row["output_sha256"])
        self.assertFalse(row.get("patches"))
        self.assertIn(path + " " + row["sha256"],
                      (build.ROOT / "module/payload-sha256.txt").read_text().splitlines())

    def test_outdoor_brightness_is_window_local_and_reversible(self):
        cfg = APKS["system/product/priv-app/OnePlusCamera/OnePlusCamera.apk"]
        spec = cfg["patches"]["classes.dex"]
        meta = build.read_json(build.ROOT / spec["port"])
        entries = [
            e for e in meta["files"] if e["path"] == "com/oneplus/camera/CameraActivity.smali"
        ]
        self.assertGreaterEqual(len(entries), 2)
        self.assertEqual(entries[0]["output_sha256"], entries[1]["input_sha256"])
        self.assertEqual(meta["output_sha256"], cfg["entries"]["classes.dex"])
        diff = (build.ROOT / entries[1]["patch"]).read_text("utf8")
        self.assertIn("SensorEventListener;", diff)
        self.assertIn("getDefaultSensor(I)", diff)
        self.assertIn("screen_brightness_mode", diff)
        self.assertIn("isPowerSaveMode()Z", diff)
        self.assertIn("getCurrentThermalStatus()I", diff)
        self.assertIn("hasWindowFocus()Z", diff)
        self.assertIn("unregisterListener", diff)
        self.assertIn("portPauseBrightness()V", diff)
        self.assertIn("portRestoreBrightness()V", diff)
        self.assertIn("0x461c4000", diff)
        self.assertIn("0x45bb8000", diff)
        self.assertIn("screenBrightness:F", diff)
        self.assertNotIn("Settings$System;->put", diff)
        self.assertNotIn("setColorMode(I)", diff)

    def test_google_lens_intent_is_optional(self):
        cfg = APKS["system/product/priv-app/OnePlusCamera/OnePlusCamera.apk"]
        meta = build.read_json(build.ROOT / cfg["patches"]["classes2.dex"]["port"])
        entries = [e for e in meta["files"] if "google-lens-intent-" in e["patch"]]
        self.assertEqual(len(entries), 3)
        self.assertEqual(meta["output_sha256"], cfg["entries"]["classes2.dex"])
        changes = {}
        for entry in entries:
            diff = (build.ROOT / entry["patch"]).read_text("utf8")
            changes[Path(entry["patch"]).stem] = (
                "\n".join(l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")),
                "\n".join(l[1:] for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")),
            )
        availability, removed = changes["google-lens-intent-availability"]
        self.assertIn("com.google.ar.lens", availability)
        self.assertIn("com.google.android.googlequicksearchbox", availability)
        self.assertIn("getLaunchIntentForPackage", availability)
        self.assertIn("if-eqz v0, :unavailable", availability)
        self.assertIn("ActivityNotFoundException", availability)
        self.assertIn("SecurityException", availability)
        self.assertIn("FEATURE_FORCE_GOOGLE_LENS_BUTTON_VISIBLE", removed)
        refresh, removed = changes["google-lens-intent-refresh"]
        self.assertIn("portIsLensAvailable()Z", refresh)
        self.assertIn("checkLensAvailability", removed)
        launch, removed = changes["google-lens-intent-click"]
        self.assertIn("portLaunchLens()V", launch)
        self.assertIn("launchLensActivity", removed)
        self.assertNotIn("LensApi;", refresh + launch)
        self.assertNotIn("portMarkLensLaunch()V", availability)
        handoff_meta = build.read_json(build.ROOT / cfg["patches"]["classes.dex"]["port"])
        handoff = next(e for e in handoff_meta["files"] if e["patch"].endswith("camera-availability-handoff.patch"))
        self.assertEqual(handoff_meta["output_sha256"], cfg["entries"]["classes.dex"])
        patch = (build.ROOT / handoff["patch"]).read_text("utf8")
        self.assertNotIn("portLensLaunchPending:Z", patch)
        self.assertIn("portBeginCameraWait()V", patch)
        self.assertNotIn("portLensReturnDelay()J", patch)
        self.assertIn("portCancelCameraWait()V", patch)
        self.assertIn(":port_preview", patch)
        self.assertIn(":port_open", patch)
        callback = next(e for e in handoff_meta["files"] if e["patch"].endswith("camera-availability-callback.patch"))
        self.assertTrue(callback["new"])
        callback_patch = (build.ROOT / callback["patch"]).read_text("utf8")
        self.assertIn("registerAvailabilityCallback", callback_patch)
        self.assertIn("unregisterAvailabilityCallback", callback_patch)
        self.assertIn("onCameraAvailable", callback_patch)

    def test_optional_service_brightness_writes_are_permission_gated(self):
        cfg = APKS["system/product/priv-app/OnePlusCameraService/OnePlusCameraService.apk"]
        spec = cfg["patches"]["classes.dex"]
        self.assertEqual(spec["kind"], "smali")
        meta = build.read_json(build.ROOT / spec["path"])
        diff = (build.ROOT / meta["files"][0]["patch"]).read_text("utf8")
        self.assertEqual(diff.count("Settings$System;->canWrite(Landroid/content/Context;)Z"), 4)
        for name in ("setAutoBrightnessAdjustmentInternal", "setHBMInternal"):
            self.assertEqual(diff.count("if-eqz v3, :port_settings_unavailable_" + name), 2)
            self.assertIn("+:port_settings_unavailable_" + name, diff.replace("+    :", "+:"))
        self.assertNotIn("WRITE_SETTINGS", (build.ROOT / "module/sepolicy.rule").read_text())
        self.assertNotIn(
            "WRITE_SETTINGS",
            (build.ROOT / "patches/oxygenos/config/com.oneplus.camera.service.xml").read_text(),
        )

    def test_self_contained_aps_payload(self):
        packaged = {r["destination"] for r in SPEC["files"]}
        paths = (build.ROOT / "module/sphal-paths.txt").read_text().splitlines()
        required = (build.ROOT / "module/rom-required-files.txt").read_text().splitlines()
        self.assertEqual(len(required), 31)
        self.assertEqual(len(required), len(set(required)))
        self.assertTrue(all(not any(c.isspace() for c in p) for p in required))
        self.assertTrue(all("system/" + p not in packaged for p in required))
        self.assertEqual(
            {p for p in paths if "system" + p not in packaged},
            {"/" + p for p in required if "/" + p in paths},
        )
        self.assertIn("/vendor/lib64/camera/CFR_para2_OnePlus_EF017_UW_snapshot.bin", paths)
        for name in (
            "libarcsoft_dualcam_refocus_preview.so",
            "libarcsoft_hdrplus_hvx_stub.so",
            "libarcsoft_high_dynamic_range_v4.so",
            "libarcsoft_hta.so",
        ):
            row = next(
                r for r in SPEC["files"] if r["destination"] == "system/vendor/lib64/" + name
            )
            self.assertEqual(len(row["patches"]), 1)
            patch = build.read_json(build.ROOT / row["patches"][0]["path"])
            self.assertEqual(len(patch["edits"]), 5)
            self.assertTrue(
                all(
                    length == 2 and replacement == "0100"
                    for _, length, replacement in patch["edits"]
                )
            )
        self.assertFalse(
            any(p.startswith("system/framework/") or p.startswith("system/bin/") for p in packaged)
        )

    def test_delta_copy_fill_literal_and_rejection(self):
        a, b = b"abcdef", b"defZZQab"
        spec = {
            "input_sha256": hashlib.sha256(a).hexdigest(),
            "output_sha256": hashlib.sha256(b).hexdigest(),
            "output_size": len(b),
            "operations": [["copy", 3, 3], ["fill", 90, 2], ["literal", "51"], ["copy", 0, 2]],
        }
        self.assertEqual(apply_delta(a, spec), b)
        with self.assertRaisesRegex(ValueError, "preimage"):
            apply_delta(b, spec)
        for op in (["copy", -1, 3], ["fill", 0, 100], ["invalid", 0, 1]):
            with self.assertRaises(ValueError):
                apply_delta(a, {**spec, "operations": [op]})
        with self.assertRaisesRegex(ValueError, "output mismatch"):
            apply_delta(a, {**spec, "output_sha256": "0" * 64})

    def test_out_of_bounds_http_read(self):
        reader = HttpRange("https://example.invalid", 100)
        for start, count in ((-1, 1), (90, 11), (0, 0)):
            with self.assertRaises(ValueError):
                reader.get(start, count)

    def test_stock_apk_patches(self):
        for dest, cfg in APKS.items():
            post_patch = cfg.get("manifest_post_patch")
            self.assertEqual(
                bool(post_patch),
                Path(dest).stem in {"OnePlusCamera", "OnePlusCameraPicProcService"},
            )
            expected = dict(cfg["entries"])
            if post_patch:
                post = build.read_json(build.ROOT / post_patch)
                self.assertEqual(post["output_sha256"], expected["AndroidManifest.xml"])
                expected["AndroidManifest.xml"] = post["input_sha256"]
            for name, stage in cfg["patches"].items():
                if stage["kind"] == "stock-dex":
                    bridge = build.read_json(build.ROOT / stage["bridge"])
                    port = build.read_json(build.ROOT / stage["port"])
                    self.assertEqual(bridge["intermediate_reference_sha256"], port["input_sha256"])
                    self.assertEqual(port["output_sha256"], expected[name])
                    self.assertEqual(port["output_sha256"], port["reference_sha256"])
                    for edit in bridge["files"] + port["files"]:
                        self.assertTrue(
                            (build.ROOT / edit["patch"])
                            .read_text(encoding="utf8")
                            .startswith("--- a/" + edit["path"] + "\n+++ b/" + edit["path"] + "\n")
                        )
                else:
                    meta = build.read_json(build.ROOT / stage["path"])
                    self.assertEqual(meta["output_sha256"], expected[name])

    def test_local_zip_read_and_reject_bad_inputs(self):
        # Minimal manifest with a 4 KiB block size and one stored operation.
        manifest = b"\x18\x80\x20"
        payload = struct.pack(">4sQQI", b"CrAU", 2, len(manifest), 0) + manifest + b"data"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ota.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("payload.bin", payload)
            size = path.stat().st_size
            with self.assertRaisesRegex(ValueError, "ZIP size"):
                LocalRange(path, size - 1)
            with LocalRange(path, size) as source:
                with self.assertRaisesRegex(ValueError, "Unexpected OTA manifest"):
                    OTA(Path(d), source)
                with patch.dict(SPEC, manifest_sha256=build.sha(manifest)):
                    ota = OTA(Path(d), source)
                self.assertEqual(ota.block, 4096)
                partition = object.__new__(Partition)
                partition.ota = ota
                self.assertEqual(
                    partition.raw({2: 0, 3: 4, 8: hashlib.sha256(b"data").digest()}), b"data"
                )
                with self.assertRaisesRegex(ValueError, "operation checksum"):
                    partition.raw({2: 0, 3: 4, 8: bytes(32)})
                with self.assertRaisesRegex(ValueError, "outside payload"):
                    partition.raw({2: 0, 3: 5, 8: bytes(32)})

    def test_stock_support_and_archive_invariants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            staging = root / "module"
            shutil.copytree(build.ROOT / "module", staging)
            (staging / "payload-sha256.txt").write_text("", encoding="utf8")
            checks = (staging / "boot-status.sh").read_text(encoding="utf8")
            self.assertIn("etc/sysconfig/opcamera-hiddenapi.xml", checks)
            self.assertNotIn("opcamera-library.xml", checks)
            self.assertNotIn("opcamera-fwk.jar", checks)
            unexpected = staging / "system/framework/opcamera-fwk.jar"
            build.write(unexpected, b"unexpected")
            with self.assertRaisesRegex(ValueError, "Unexpected framework payload"):
                build.package(staging, root / "bad.zip")
            unexpected.unlink()
            build.package(staging, root / "stock.zip")
