import hashlib
import json
import struct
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

    def test_canonicalize_only_pinned_linux_preimage(self):
        # Small synthetic ELF64 with the same section layout as the pinned build.
        def fixture(comment, note):
            header = bytearray(64)
            header[:6] = b"\x7fELF\x02\x01"
            names = b"\0.note.gnu.build-id\0.comment\0.shstrtab\0"
            data = header + note + comment + names
            comment_offset = len(header) + len(note)
            string_offset = comment_offset + len(comment)
            data.extend(b"\0" * (-len(data) % 8))
            struct.pack_into("<Q", data, 40, len(data))
            struct.pack_into("<HHH", data, 58, 64, 4, 3)
            for row in (
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (names.index(b".note"), 7, 2, 0, 64, len(note), 0, 0, 4, 0),
                (names.index(b".comment"), 1, 0x30, 0, comment_offset, len(comment), 0, 0, 1, 1),
                (names.index(b".shstrtab"), 3, 0, 0, string_offset, len(names), 0, 0, 1, 0),
            ):
                data.extend(struct.pack("<II4QII2Q", *row))
            return bytes(data)
        raw = fixture(b"compiler\0\0linker\0", b"old!")
        expected = fixture(b"compiler\0extra\0\0linker\0", b"new!")
        spec = {
            "output_size": len(expected),
            "output_sha256": hashlib.sha256(expected).hexdigest(),
            "linux_reference": {
                "size": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "reference_comment_extra": "extra",
                "reference_build_id_note": b"new!".hex(),
            },
        }
        self.assertEqual(m.canonicalize_output(expected, spec), expected)
        self.assertEqual(m.canonicalize_output(raw, spec), expected)
        with self.assertRaisesRegex(ValueError, "differs from verified reference"):
            m.canonicalize_output(raw[:-1] + bytes([raw[-1] ^ 1]), spec)
        with self.assertRaisesRegex(ValueError, "Canonical metadata ELF"):
            m.canonicalize_output(raw, {**spec, "output_sha256": "0" * 64})
