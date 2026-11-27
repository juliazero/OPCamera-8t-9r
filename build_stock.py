"""Build the experimental stock-OxygenOS port without a DerpFest ROM download.

One exact compatibility JAR is still required locally; see migration docs.
Do not install this experimental build without device validation.
"""
import argparse
from pathlib import Path
import shutil
import tempfile
import zipfile

import build
from scripts import stock_extract, stock_native, stock_dex, toolchain as tc

ROOT = build.ROOT
SPEC = build.read_json(ROOT/"oxygenos-sources.json")
APKS = build.read_json(ROOT/"oxygenos-apks.json")


def unpack_compatibility(module, output):
    """Read only the remaining compatibility JAR from a local stable ZIP."""
    mapping={
        "system/system/framework/oplus-fwk.jar":"system/framework/opcamera-fwk.jar",
    }
    refs=build.source_refs()
    with zipfile.ZipFile(module) as z:
        for path,member in mapping.items():
            data=z.read(member)
            build.require(build.sha(data)==refs[path],"Compatibility module hash mismatch: "+member)
            dest=output/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
    return output


def prepare_native(stock, inputs, fallback, upstream, offline):
    stock_native.reconstruct(stock,inputs)
    app_sources = {cfg["source"]["path"] for cfg in build.SOURCES["apks"].values()}
    for row in SPEC["files"]:
        path = row["source"]
        if path in app_sources or row.get("match") or row.get("compat_patch") or row.get("generated_config") or row.get("stock_output_patch"):
            continue
        if row.get("upstream_fallback"):
            info = row["upstream_fallback"]
            cached = upstream/path
            if not cached.exists() and not offline:
                tc.download(info["url"],cached,info["sha256"])
            source = build.verify_input(upstream,path,row["derp_sha256"])
        else:
            source = build.verify_input(fallback,path,row["derp_sha256"])
        dest = inputs/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,dest)
        print("Verified compatibility input",path,flush=True)


def stock_apk(stock, inputs, dest, cfg, tools, key, pw, work):
    work.mkdir(parents=True,exist_ok=True)
    original = build.verify_input(stock,cfg["stock_path"],cfg["sha256"])
    dexdir = work/"dex"
    if any(s["kind"]=="stock-dex" for s in cfg["patches"].values()):
        stock_dex.rebuild(original,dexdir,tools)
    unsigned,aligned = work/"unsigned.apk",work/"aligned.apk"
    with zipfile.ZipFile(original) as a, zipfile.ZipFile(unsigned,"w",allowZip64=False) as z:
        for i in a.infolist():
            name = i.filename
            if name in cfg["remove"]:
                continue
            data = a.read(name)
            if name in cfg["patches"]:
                spec = cfg["patches"][name]
                kind = spec["kind"]
                if kind=="stock-dex":
                    data=(dexdir/name).read_bytes()
                else:
                    meta=build.read_json(ROOT/spec["path"])
                    if kind=="smali":
                        data=build.apply_smali(data,meta,tools,work/name)
                    elif kind=="binary":
                        data=build.apply_binary(data,meta)
                    elif kind=="delta":
                        data=stock_native.apply_delta(data,meta)
                    else:
                        raise ValueError("Unknown stock APK patch type")
            build.require(build.sha(data)==cfg["entries"][name],"Stock APK output mismatch: "+name)
            # Original OEM ZIP extra fields include stale alignment metadata.
            i.extra=b""
            z.writestr(i,data)
        for name,source in cfg["add"].items():
            data=build.get_source(inputs,source)
            build.require(build.sha(data)==cfg["entries"][name],"Stock DSP asset mismatch: "+name)
            z.writestr(name,data)
    tc.run(tools["align"],"-P","16","-f","4",unsigned,aligned)
    dest.parent.mkdir(parents=True,exist_ok=True)
    tc.run(tools["java"],"-jar",tools["signer"],"sign","--ks",key,"--ks-key-alias","opcamera",
           "--ks-pass","file:"+str(pw),"--v1-signing-enabled","false","--v2-signing-enabled","true",
           "--v3-signing-enabled","true","--v4-signing-enabled","false","--out",dest,aligned)
    build.verify_apk(dest,cfg,tools)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock",type=Path,default=ROOT/".work"/"oxygenos-files")
    parser.add_argument("--cache",type=Path,default=ROOT/".work"/"oos603")
    parser.add_argument("--upstream",type=Path,default=ROOT/".work"/"upstream-exact")
    compatibility=parser.add_mutually_exclusive_group(required=True)
    compatibility.add_argument("--fallback",type=Path,
                               help="Directory holding the exact local compatibility JAR")
    compatibility.add_argument("--fallback-module",type=Path,
                               help="Local reference stable module ZIP; reads only the compatibility JAR")
    parser.add_argument("--output",type=Path,default=ROOT/"dist"/"OPCamera-v1.0.2-oos-stdcpp-test.zip")
    parser.add_argument("--jdk",type=Path)
    parser.add_argument("--jadx",type=Path)
    parser.add_argument("--sdk",type=Path)
    parser.add_argument("--erofs",type=Path)
    parser.add_argument("--offline",action="store_true")
    args = parser.parse_args()
    build.require(not args.output.exists(),"Output already exists")
    # Only stock inputs actually used by this build are downloaded.
    rows=[r for r in SPEC["files"] if r.get("match") or r.get("compat_patch") or r.get("stock_output_patch") or
          any(c["stock_path"]==r.get("stock_path") for c in APKS.values())]
    missing=[r for r in rows if not (args.stock/r["stock_path"]).is_file()]
    build.require(not (args.offline and missing),"Missing stock inputs in offline mode")
    tc.OFFLINE=args.offline
    tools=tc.bootstrap(args.jdk,args.jadx,args.sdk,bool(missing),args.erofs)
    if missing:
        stock_extract.extract_all(missing,args.cache.resolve(),args.stock.resolve(),tools["erofs"])
    for row in rows:
        build.verify_input(args.stock,row["stock_path"],row["sha256"])
    key,pw=build.local_key(tools)
    workroot=ROOT/".work"
    workroot.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stock-build-",dir=workroot) as d:
        work=Path(d)
        inputs=work/"inputs"
        fallback=args.fallback if args.fallback else unpack_compatibility(args.fallback_module,work/"compatibility")
        prepare_native(args.stock,inputs,fallback,args.upstream,args.offline)
        staging=work/"module"
        shutil.copytree(ROOT/"module",staging)
        shutil.copyfile(ROOT/"CHANGELOG.md",staging/"CHANGELOG.md")
        prop=staging/"module.prop"
        prop.write_text(prop.read_text(encoding="utf8").replace("version=1.0.2\n","version=1.0.2-oos-stdcpp-test\n"),
                        encoding="utf8",newline="\n")
        by_source={row["source"]:row for row in SPEC["files"]}
        allowlist=staging/"blob-allowed-hashes.txt"
        hashes=allowlist.read_text(encoding="utf8")
        for dest,cfg in build.SOURCES["files"].items():
            row=by_source[cfg["source"]["path"]]
            if row.get("stock_output_patch"):
                source=build.verify_input(args.stock,row["stock_path"],row["sha256"])
                data=stock_native.apply_delta(source.read_bytes(),build.read_json(ROOT/row["stock_output_patch"]))
                build.require(build.sha(data)==row["stock_output_sha256"],"Stock replacement hash mismatch: "+dest)
                before=dest.removeprefix("system/")+" "+cfg["output_sha256"]
                after=dest.removeprefix("system/")+" "+row["stock_output_sha256"]
                build.require(hashes.count(before)==1,"Missing or ambiguous stock native allowlist entry")
                hashes=hashes.replace(before,after)
                build.write(staging/dest,data)
                print("Verified stock replacement",dest,flush=True)
                continue
            data=build.get_source(inputs,cfg["source"])
            if "patch" in cfg:
                data=build.apply_binary(data,build.read_json(ROOT/cfg["patch"]))
            build.require(build.sha(data)==cfg["output_sha256"],"Native output mismatch: "+dest)
            build.write(staging/dest,data)
        allowlist.write_text(hashes,encoding="utf8",newline="\n")
        for dest,cfg in APKS.items():
            stock_apk(args.stock,inputs,staging/dest,cfg,tools,key,pw,work/Path(dest).stem)
        build.package(staging,args.output.resolve())


if __name__=="__main__":
    main()
