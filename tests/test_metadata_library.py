import json
from pathlib import Path
import unittest
from scripts import metadata_library as m
from scripts.stock_extract import APKS


class MetadataLibraryTests(unittest.TestCase):
    def test_pinned_app_local_replacement(self):
        spec = json.loads((m.CONFIG / "metadata.json").read_text(encoding="utf8"))
        entry = "lib/arm64-v8a/libcamera_metadata.so"
        targets = [cfg for cfg in APKS.values() if entry in cfg["entries"]]
        self.assertEqual(len(targets), 2)
        for cfg in targets:
            self.assertNotIn(entry, cfg["remove"])
            self.assertEqual(cfg["patches"][entry]["kind"], "aosp-metadata")
            self.assertEqual(cfg["entries"][entry], spec["output_sha256"])
        self.assertEqual(spec["ndk_version"], "r29")
        self.assertEqual(len(spec["windows_tool_sha256"]), 4)
        for row in spec["sources"].values():
            self.assertEqual(len(row["revision"]), 40)
            self.assertEqual(len(row["sha256"]), 64)

    def test_reject_wrong_preimage_before_build(self):
        spec = json.loads((m.CONFIG / "metadata.json").read_text(encoding="utf8"))
        with self.assertRaisesRegex(ValueError, "preimage"):
            m.rebuild(b"not the original library", spec)
