#!/usr/bin/env python3
"""Build a local OPCamera module from verified donor files and patches."""
from pathlib import Path
import argparse, hashlib, json, os, secrets, shutil, subprocess, sys, tempfile, zipfile
from scripts import payload, toolchain as tc

ROOT=Path(__file__).resolve().parent
SOURCES=json.loads((ROOT/"sources.json").read_text(encoding="utf-8-sig"))
VERSION=SOURCES["release"]

def sha(b):return hashlib.sha256(b).hexdigest()
def require(value,message):
    if not value:raise ValueError(message)
def read_json(p):return json.loads(Path(p).read_text(encoding="utf-8-sig"))
def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(b)
def source_refs():
    refs={}
    for cfg in list(SOURCES["files"].values())+list(SOURCES["apks"].values()):
        for s in [cfg["source"],*cfg.get("add",{}).values()]:
            require(s["rom"]=="november","Unexpected donor selection")
            if s["path"] in refs:require(refs[s["path"]]==s["sha256"],"Conflicting source hashes")
            refs[s["path"]]=s["sha256"]
    return refs

def verify_input(inputs,p,h):
    f=inputs/p
    require(f.is_file() and tc.filehash(f)==h,"Missing or incompatible donor file: "+p)
    return f

def prepare_sources(args,tools):
    inputs=args.inputs.resolve();refs=source_refs()
    for path,h in refs.items():
        f=inputs/path
        if f.exists():verify_input(inputs,path,h)
    missing=[p for p in refs if not (inputs/p).is_file()]
    if not missing:
        print("Verified",len(refs),"original donor files",flush=True);return inputs
    if args.offline:
        raise ValueError("Offline mode: missing donor files. See sources.json.")
    image_dir=args.images.resolve() if args.images else ROOT/".work"/"images"
    # Exact expected partition digests from the pinned November OTA manifest.
    expected=SOURCES["roms"]["november"]["partitions"]
    parts={p.split("/",1)[0] for p in missing}
    images={}
    for part in parts:
        p=image_dir/(part+".img")
        if p.is_file():
            require(tc.filehash(p)==expected[part],"Wrong partition image: "+str(p))
            images[part]=p
    needed=parts-images.keys()
    if needed:
        rom=args.rom.resolve() if args.rom else tc.download(SOURCES["roms"]["november"]["url"],ROOT/".work"/"donor.zip")
        require(zipfile.is_zipfile(rom),"Not a ROM ZIP; obtain the exact donor listed in README.md")
        images.update(payload.extract_images(rom,image_dir,needed))
    for part in sorted(parts):
        paths=[p for p in missing if p.startswith(part+"/")]
        image=images[part]
        if part in ("product","system"):
            ext=payload.Ext4(image)
            try:
                for p in paths:ext.extract(p.split("/",1)[1],inputs/p)
            finally:ext.close()
        else:
            require(tools["erofs"] is not None,"Missing dump.erofs")
            for p in paths:
                b=subprocess.check_output([str(tools["erofs"]),"--cat","--path=/"+p.split("/",1)[1],str(image)])
                require(sha(b)==refs[p],"Extracted file hash mismatch: "+p)
                write(inputs/p,b)
        for p in paths:verify_input(inputs,p,refs[p])
    print("Verified",len(refs),"original donor files",flush=True)
    return inputs

def apply_binary(data,patch):
    require(sha(data)==patch["input_sha256"],"Binary patch preimage mismatch")
    out=bytearray(data)
    last=len(data)
    for off,count,h in reversed(patch["edits"]):
        require(0<=off<=off+count<=last,"Overlapping or invalid binary edits")
        out[off:off+count]=bytes.fromhex(h);last=off
    require(sha(out)==patch["output_sha256"],"Binary patch output mismatch")
    return bytes(out)

def apply_smali(data,patch,tools,work):
    require(sha(data)==patch["input_sha256"],"DEX preimage mismatch")
    work.mkdir(parents=True,exist_ok=True)
    dex=work/"original.dex";dex.write_bytes(data);smali=work/"smali"
    tc.run(tools["java"],"-cp",tools["smali"],"com.android.tools.smali.baksmali.Main","disassemble",dex,"-o",smali)
    for edit in patch["files"]:
        p=smali/edit["path"]
        require(p.resolve().is_relative_to(smali.resolve()),"Invalid patch path")
        original=p.read_text(encoding="utf8")
        require(sha(original.encode())==edit["input_sha256"],"Smali preimage mismatch: "+edit["path"])
        lines=original.splitlines(keepends=True);last=len(lines)
        for off,count,new in reversed(edit["edits"]):
            require(0<=off<=off+count<=last,"Overlapping or invalid Smali edits")
            lines[off:off+count]=new;last=off
        patched="".join(lines)
        require(sha(patched.encode())==edit["output_sha256"],"Smali output mismatch: "+edit["path"])
        p.write_text(patched,encoding="utf8",newline="\n")
    output=work/"patched.dex"
    tc.run(tools["java"],"-cp",tools["smali"],"com.android.tools.smali.smali.Main","assemble",smali,"-o",output)
    b=output.read_bytes()
    require(sha(b)==patch["output_sha256"],"Assembled DEX differs from verified reference")
    return b

def get_source(inputs,s):
    return verify_input(inputs,s["path"],s["sha256"]).read_bytes()

def local_key(tools):
    directory=ROOT/".keys";directory.mkdir(exist_ok=True)
    key=directory/"opcamera.p12";password=directory/"password.txt"
    require(key.exists()==password.exists(),"Incomplete signing key; restore your original key/password pair")
    if not key.exists():
        password.write_text(secrets.token_urlsafe(32),encoding="ascii")
        if os.name!="nt":password.chmod(0o600)
        tc.run(tools["keytool"],"-genkeypair","-keystore",key,"-storetype","PKCS12","-alias","opcamera","-keyalg","RSA","-keysize","3072","-validity","10000","-dname","CN=OPCamera local build","-storepass:file",password)
        if os.name!="nt":key.chmod(0o600)
    return key,password

def verify_apk(p,cfg,tools):
    tc.run(tools["java"],"-jar",tools["signer"],"verify","--verbose",p)
    tc.run(tools["align"],"-c","-P","16","4",p)
    with zipfile.ZipFile(p) as z:
        require(z.testzip() is None,"APK CRC failure")
        require(set(z.namelist())==set(cfg["entries"]),"Unexpected APK entry list")
        for name,h in cfg["entries"].items():
            require(sha(z.read(name))==h,"APK entry differs from reference: "+name)

def build_apk(inputs,dest,cfg,tools,key,pw,work):
    work.mkdir(parents=True,exist_ok=True)
    unsigned=work/"unsigned.apk";aligned=work/"aligned.apk"
    original=verify_input(inputs,cfg["source"]["path"],cfg["source"]["sha256"])
    with zipfile.ZipFile(original) as a,zipfile.ZipFile(unsigned,"w",allowZip64=False) as z:
        for i in a.infolist():
            name=i.filename
            if name in cfg["remove"]:continue
            data=a.read(name)
            if name in cfg["patches"]:
                spec=cfg["patches"][name];patch=read_json(ROOT/spec["path"])
                if spec["kind"]=="smali":
                    data=apply_smali(data,patch,tools,work/name)
                elif spec["kind"]=="binary":
                    data=apply_binary(data,patch)
                else:raise ValueError("Unknown patch type")
            require(sha(data)==cfg["entries"][name],"Patched APK entry hash mismatch: "+name)
            z.writestr(i,data)
        for name,s in cfg["add"].items():
            data=get_source(inputs,s)
            require(sha(data)==cfg["entries"][name],"DSP asset mismatch: "+name)
            z.writestr(name,data)
    tc.run(tools["align"],"-P","16","-f","4",unsigned,aligned)
    dest.parent.mkdir(parents=True,exist_ok=True)
    tc.run(tools["java"],"-jar",tools["signer"],"sign","--ks",key,"--ks-key-alias","opcamera","--ks-pass","file:"+str(pw),"--v1-signing-enabled","false","--v2-signing-enabled","true","--v3-signing-enabled","true","--v4-signing-enabled","false","--out",dest,aligned)
    verify_apk(dest,cfg,tools)

def package(staging,output):
    items={p.relative_to(staging).as_posix():p for p in staging.rglob("*") if p.is_file()}
    manifest={n:tc.filehash(p) for n,p in items.items()}
    for line in (staging/"blob-allowed-hashes.txt").read_text(encoding="utf8").splitlines():
        p,h,*_=line.split()
        require(manifest["system/"+p]==h,"Native payload allowlist mismatch: "+p)
    require(not any(n.startswith("system/bin/") for n in items),"Unexpected system binary")
    require([n for n in items if n.startswith("system/framework/")]==["system/framework/opcamera-fwk.jar"],"Unexpected framework payload")
    write(staging/"SHA256SUMS.txt","".join(h+"  "+n+"\n" for n,h in sorted(manifest.items())).encode())
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=output.with_suffix(".partial")
    with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(staging.rglob("*")):
            if not p.is_file():continue
            n=p.relative_to(staging).as_posix()
            i=zipfile.ZipInfo(n);i.create_system=3
            i.external_attr=(0o100755 if n.endswith(".sh") else 0o100644)<<16
            z.writestr(i,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    with zipfile.ZipFile(tmp) as z:
        require(z.testzip() is None,"ZIP CRC failure")
        require(len(z.namelist())==len(set(z.namelist())),"Duplicate ZIP entries")
        require(set(z.namelist())==set(manifest)|{"SHA256SUMS.txt"},"Unexpected ZIP content")
        for n,h in manifest.items():require(sha(z.read(n))==h,"ZIP checksum mismatch: "+n)
    tmp.replace(output)
    print("Built:",output,"\nSHA-256:",tc.filehash(output),"\nVerified payload entries:",len(manifest),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom",type=Path,help="Use a locally downloaded exact November donor ROM ZIP")
    parser.add_argument("--inputs",type=Path,default=ROOT/"inputs",help="Verified extracted donor files")
    parser.add_argument("--images",type=Path,help="Directory of exact extracted partition images")
    parser.add_argument("--jdk",type=Path,help="Existing JDK home")
    parser.add_argument("--jadx",type=Path,help="Exact pinned JADX all-in-one JAR")
    parser.add_argument("--sdk",type=Path,help="Existing Android Build Tools 36.0.0 directory")
    parser.add_argument("--erofs",type=Path,help="Existing dump.erofs executable")
    parser.add_argument("--offline",action="store_true",help="Use complete local input directory and cached/supplied tools; no downloads")
    parser.add_argument("--extract-only",action="store_true")
    parser.add_argument("--output",type=Path,default=ROOT/"dist"/("OPCamera-v"+VERSION+"-8T-9R.zip"))
    args=parser.parse_args()
    require(sys.version_info>=(3,12),"Python 3.12+ required")
    require(not args.output.exists() or args.extract_only,"Output exists; choose a different --output or remove the old build")
    need_erofs=any(not (args.inputs/p).is_file() and p.startswith(("vendor/","odm/")) for p in source_refs())
    tc.OFFLINE=args.offline
    tools=tc.bootstrap(args.jdk,args.jadx,args.sdk,need_erofs,args.erofs)
    inputs=prepare_sources(args,tools)
    if args.extract_only:return
    key,pw=local_key(tools)
    workroot=ROOT/".work";workroot.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="build-",dir=workroot) as d:
        work=Path(d);staging=work/"module"
        shutil.copytree(ROOT/"module",staging)
        shutil.copyfile(ROOT/"CHANGELOG.md",staging/"CHANGELOG.md")
        for dest,cfg in SOURCES["files"].items():
            data=get_source(inputs,cfg["source"])
            if "patch" in cfg:data=apply_binary(data,read_json(ROOT/cfg["patch"]))
            require(sha(data)==cfg["output_sha256"],"Native/support output mismatch: "+dest)
            write(staging/dest,data)
        for dest,cfg in SOURCES["apks"].items():
            print("Building",Path(dest).name,flush=True)
            build_apk(inputs,staging/dest,cfg,tools,key,pw,work/Path(dest).stem)
        package(staging,args.output.resolve())

if __name__=="__main__":
    try:main()
    except (ValueError,OSError,subprocess.CalledProcessError,zipfile.BadZipFile) as e:
        print("Build failed:",e,file=sys.stderr)
        sys.exit(1)

