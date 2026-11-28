import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import release


class ReleaseTests(unittest.TestCase):
    def test_version_selection_and_monotonic_code(self):
        previous = ("1.0.2", 112)
        cases = (
            ("patch", "", ("1.0.3", 113)),
            ("minor", "", ("1.1.0", 113)),
            ("major", "", ("2.0.0", 113)),
            ("custom", "1.5.4", ("1.5.4", 113)),
        )
        for mode, custom, expected in cases:
            with self.subTest(mode=mode):
                self.assertEqual(release.release_version("1.0.2", 112, mode, custom, previous), expected)
        self.assertEqual(release.release_version("1.2.0", 125, "current", "", previous), ("1.2.0", 125))
        self.assertEqual(release.release_version("1.2.0", 110, "patch", "", previous), ("1.2.1", 113))
        for args in (
            ("1.0.2", 112, "current", "", previous),
            ("1.0.3", 112, "current", "", previous),
            ("1.0.3", 113, "custom", "1.0.1", previous),
            ("1.0.3", 113, "custom", "1.1", previous),
            ("1.0.3", 113, "patch", "2.0.0", previous),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                release.release_version(*args)

    def test_artifact_metadata_and_repository_track(self):
        meta = release.read_metadata()
        track = json.loads((release.ROOT / "track.json").read_text(encoding="utf8"))
        self.assertEqual(track["id"], meta["id"])
        self.assertEqual(track["update_to"], meta["updateJson"])
        version = meta["version"]
        package = release.zip_name(version)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bundle = folder / package
            with zipfile.ZipFile(bundle, "w") as archive:
                archive.writestr("module.prop", release.MODULE_PROP.read_bytes())
                archive.writestr("CHANGELOG.md", b"# Changes\n")
            release.make_assets(folder)
            update = json.loads((folder / "update.json").read_text(encoding="utf8"))
            self.assertEqual(update["version"], version)
            self.assertEqual(update["versionCode"], int(meta["versionCode"]))
            self.assertEqual(update["zipUrl"], track["source"] + f"/releases/download/v{version}/{package}")
            self.assertEqual(update["changelog"], track["source"] + f"/releases/download/v{version}/CHANGELOG.md")
            self.assertEqual((folder / "CHANGELOG.md").read_bytes(), b"# Changes\n")
            with patch.object(release, "read_metadata", return_value={**meta, "versionCode": "2147483647"}):
                with self.assertRaisesRegex(ValueError, "differs"):
                    release.make_assets(folder)

    def test_sync_feed_accepts_published_version_once(self):
        meta = release.read_metadata()
        previous = release.update_data({**meta, "version": "1.0.2", "versionCode": "112"})
        published = release.update_data({**meta, "version": "1.0.3", "versionCode": "113"})
        with tempfile.TemporaryDirectory() as tmp:
            feed = Path(tmp) / "current.json"
            asset = Path(tmp) / "downloaded.json"
            release.write_update(feed, previous)
            with patch.object(release, "UPDATE_FEED", feed):
                release.write_update(asset, published)
                with self.assertRaisesRegex(ValueError, "differs"):
                    release.sync_feed(asset, "v1.0.4")
                self.assertEqual(json.loads(feed.read_text()), previous)
                release.sync_feed(asset, "v1.0.3")
                release.sync_feed(asset, "v1.0.3")
                self.assertEqual(json.loads(feed.read_text()), published)
                release.write_update(asset, previous)
                with self.assertRaisesRegex(ValueError, "must be newer"):
                    release.sync_feed(asset, "v1.0.2")
