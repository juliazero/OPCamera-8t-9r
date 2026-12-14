import hashlib
import unittest
import build


def sha(x):
    return hashlib.sha256(x).hexdigest()


class PatchTests(unittest.TestCase):
    def test_binary_insert_delete(self):
        a = b"abcdef"
        b = b"aXYdef!"
        spec = {
            "input_sha256": sha(a),
            "output_sha256": sha(b),
            "edits": [[1, 2, "5859"], [6, 0, "21"]],
        }
        self.assertEqual(build.apply_binary(a, spec), b)
        with self.assertRaises(ValueError):
            build.apply_binary(b, spec)
