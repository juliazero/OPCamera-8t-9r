import tempfile
import unittest
from pathlib import Path
from scripts import build_local


class LocalBuildTests(unittest.TestCase):
    def test_explicit_profile(self):
        with tempfile.TemporaryDirectory() as d:
            key = Path(d) / "test.p12"
            password = Path(d) / "password.txt"
            key.touch()
            password.touch()
            profile = {
                "signing_key": str(key),
                "signing_password_file": str(password),
                "signing_alias": "example",
                "sdk": "sdk-dir",
            }
            output = Path(d) / "out.zip"
            args = build_local.command(profile, output)
            self.assertIn("--offline", args)
            self.assertEqual(args[args.index("--signing-alias") + 1], "example")
            self.assertEqual(args[args.index("--signing-key") + 1], str(key))
            self.assertEqual(args[args.index("--output") + 1], str(output))
            self.assertIn("--online-zip", build_local.command(profile, output, True))

    def test_incomplete_or_unexpected_profile_rejected(self):
        for profile in (
            {},
            {"signing_key": "some.p12"},
            {"password": "unexpected-field"},
            {"signing_key": "missing.p12", "signing_password_file": "missing.txt"},
        ):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                build_local.command(profile, Path("out.zip"))
