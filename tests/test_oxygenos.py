import hashlib
from pathlib import Path
import unittest

import build
import build_stock
from scripts.stock_native import apply_delta
from scripts.stock_extract import SPEC, HttpRange


class OxygenosTests(unittest.TestCase):
    def test_source_manifest_and_patch_hashes(self):
        rows = SPEC["files"]
        refs = build.source_refs()
        self.assertEqual(len(rows),69)
        self.assertEqual({r["source"]:r["derp_sha256"] for r in rows},refs)
        self.assertEqual(sum("stock_path" in r for r in rows),66)
        self.assertEqual(sum(bool(r.get("match")) for r in rows),55)
        self.assertEqual(sum("compat_patch" in r for r in rows),5)
        for row in rows:
            if row.get("match"):
                self.assertEqual(row["sha256"],row["derp_sha256"])
            if "compat_patch" in row:
                p=build.read_json(build.ROOT/row["compat_patch"])
                self.assertEqual(p["input_sha256"],row["sha256"])
                self.assertEqual(p["output_sha256"],row["derp_sha256"])
                self.assertLess(sum(len(op[1])//2 for op in p["operations"]
                                    if op[0]=="literal"),2000)
            if "generated_config" in row:
                p=build.ROOT/row["generated_config"]
                self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),
                                 row["derp_sha256"])
        app=build.SOURCES["apks"]["system/product/priv-app/OnePlusCamera/OnePlusCamera.apk"]
        n=0
        for dex in ("classes.dex","classes2.dex"):
            bridge=build.read_json(build.ROOT/"patches/oxygenos"/dex.removesuffix(".dex")/"metadata.json")
            port=build.read_json(build.ROOT/app["patches"][dex]["path"])
            self.assertEqual(bridge["intermediate_reference_sha256"],port["input_sha256"])
            for edit in bridge["files"]:
                p=build.ROOT/edit["patch"]
                self.assertTrue(p.read_text(encoding="utf8").startswith("--- a/"+edit["path"]+"\n"))
                n+=1
        self.assertEqual(n,20)

    def test_delta_copy_fill_literal_and_rejection(self):
        a,b=b"abcdef",b"defZZQab"
        spec={"input_sha256":hashlib.sha256(a).hexdigest(),
              "output_sha256":hashlib.sha256(b).hexdigest(),"output_size":len(b),
              "operations":[["copy",3,3],["fill",90,2],["literal","51"],["copy",0,2]]}
        self.assertEqual(apply_delta(a,spec),b)
        with self.assertRaisesRegex(ValueError,"preimage"):
            apply_delta(b,spec)
        for op in (["copy",-1,3],["fill",0,100],["invalid",0,1]):
            with self.assertRaises(ValueError):
                apply_delta(a,{**spec,"operations":[op]})
        with self.assertRaisesRegex(ValueError,"output mismatch"):
            apply_delta(a,{**spec,"output_sha256":"0"*64})

    def test_out_of_bounds_http_read(self):
        reader=HttpRange("https://example.invalid",100)
        for start,count in ((-1,1),(90,11),(0,0)):
            with self.assertRaises(ValueError):
                reader.get(start,count)


    def test_stock_apk_manifest(self):
        for dest,cfg in build_stock.APKS.items():
            stable=build.SOURCES["apks"][dest]["entries"]
            row=next(r for r in SPEC["files"] if r.get("stock_path")==cfg["stock_path"])
            self.assertEqual(cfg["sha256"],row["sha256"])
            if Path(dest).stem!="OnePlusCamera":
                self.assertEqual(cfg["entries"],stable)
            else:
                def nonresource(entries):
                    return {n:h for n,h in entries.items() if not n.startswith("res/") and n!="resources.arsc"}
                self.assertEqual(nonresource(cfg["entries"]),nonresource(stable))
            for name,patch in cfg["patches"].items():
                if patch["kind"]!="stock-dex":
                    meta=build.read_json(build.ROOT/patch["path"])
                    self.assertEqual(meta["output_sha256"],cfg["entries"][name])
        theme=build.read_json(build.ROOT/"patches/oxygenos/resources/color-theme.json")
        self.assertEqual(len(theme["changes"]),44)

    def test_pinned_upstream_and_local_compatibility(self):
        upstream=[r for r in SPEC["files"] if r.get("upstream_fallback")]
        self.assertEqual(len(upstream),2)
        for row in upstream:
            info=row["upstream_fallback"]
            self.assertEqual(info["sha256"],row["derp_sha256"])
            self.assertIn(info["commit"],info["url"])
            self.assertEqual(len(info["commit"]),40)

    def test_stock_stdcpp_replacement(self):
        row=next(r for r in SPEC["files"] if r["source"]=="vendor/lib64/libstdc++_vendor.so")
        patch=build.read_json(build.ROOT/row["stock_output_patch"])
        self.assertEqual(patch["input_sha256"],row["sha256"])
        self.assertEqual(patch["output_sha256"],row["stock_output_sha256"])
        self.assertNotEqual(row["stock_output_sha256"],row["derp_sha256"])
        self.assertEqual(patch["output_size"],19904)
        self.assertEqual(sum(len(op[1])//2 for op in patch["operations"] if op[0]=="literal"),48)
