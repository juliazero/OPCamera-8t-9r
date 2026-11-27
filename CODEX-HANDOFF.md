# Codex handoff — OPCamera OxygenOS migration (2026-11-27)

## Resume here

Repository: `C:\Workdir\OPCamera-source`
Branch: `research/oxygenos-base`
Public stable `main` / `origin/main`: 20ca70fd103c920344ab651e1b2fdf86cd3729fd.
Do not merge or push the research branch until explicitly requested.

Latest user decisions:
- Build the port from official OxygenOS and source-only patches; use selective
  OTA byte-range downloads, not whole ROM downloads.
- Use the stock OxygenOS C++ runtime renamed to libstdc++_vendor.so.
- **Drop the extra opcamera-fwk.jar entirely unless an actual equivalent
  source is found in official OxygenOS.** Do not compile the custom-ROM JAR
  or seek another custom-ROM donor for it as the default next step.
- Preserve the original target ROM's bootclasspath, cameraserver and system
  binaries. SELinux must stay Enforcing. Keep full validated native camera
  payload and private DSP assets. Never commit proprietary blobs, APKs,
  signing keys or passwords. No wipe/uninstall of camera data.

## Completed and verified

See docs/OXYGENOS-MIGRATION.md for the previous stock extraction and
reconstruction (62 exact non-APK inputs, two additional upstream vendor
libraries, all three APKs built from stock). Both main DEX files and all
non-resource entries match the stable reference. Colors and two semantic
XML changes are reproduced; original stock icon and PNG encodings retained.

The C++ runtime replacement is now implemented in build_stock.py.
Input: official OOS KB2003_14.0.0.603(EX01)
`vendor/lib64/libstdc++.so`, 19,448 bytes, SHA-256
fd016cc755b7b86a9130ff318fdf8f704e2d4871abf705fdba210fa0aacf78df.
Output: `system/vendor/lib64/libstdc++_vendor.so`, 19,904 bytes, SHA-256
11063ff4dd1e7487d29f67f6956344bf40963fdcdcad0457ba1cd2beff42e14a.
Patch: patches/oxygenos/native/libstdc++-vendor-soname.json.
48 literal bytes; old dynamic string table copied, new SONAME appended.
Relocated .dynstr to end of existing RW LOAD within GNU RELRO; extended
LOAD and RELRO file coverage, fixed DT_STRTAB/DT_STRSZ/DT_SONAME, base
version definition name/hash, section offsets. No executable instructions
changed. .text, .plt, .dynsym, .gnu.version, .gnu.version_r, .gnu.hash,
relocations and unwind sections compared byte-identical to stock.
All 13 exports match the reference library and use LIBC_O. Only
libaps_frame_registration.so imports four new/delete symbols;
libyuv2.so declares DT_NEEDED without directly importing those exports.
Builder includes stock replacement's exact hash in its generated native
allowlist, leaves stable source manifest and module templates unchanged.

Physical OnePlus 8T isolated shell test: AArch64 PIE probe compiled with
local LLVM clang and lld, using pulled bionic libc/libdl, ran with
LD_LIBRARY_PATH=/data/local/tmp/opcamera-stdcpp-trial:/vendor/lib64.
dladdr identified the trial library; 100 cycles of scalar and array
allocation/deallocation PASS; both libyuv2.so and
libaps_frame_registration.so dlopen RTLD_NOW PASS.
This is NOT a camera process namespace or end-to-end photo regression.
Probe source and binary are in .work/stock-stdcpp-trial/; generation script
.work/stock-stdcpp-soname.py. Trial files on phone only in
/data/local/tmp/opcamera-stdcpp-trial. No module/APK installation performed.

Complete offline stock build succeeded, 15/15 unit tests, 79 validated
payload entries, all three APK signature and alignment checks passed.
`dist/OPCamera-v1.0.2-oos-stdcpp-test.zip`
207,859,640 bytes, SHA-256
8c8fbc40a32c83e283ad473c60accfb8aeb6f33fb4d7191d068cf609de9a4da4.
Compared with previous dist/OPCamera-v1.0.2-oos-test.zip, only the runtime,
allowlist, module.prop, checksum manifest, and PicProc APK container differ;
all entries inside all three APKs identical. The build uses a different
local signing key from the installed stable module. DO NOT install it
directly over current apps.

Reproduce current stage:
```powershell
Set-Location 'C:\Workdir\OPCamera-source'
py -3.12 -m unittest discover -s tests -v
py -3.12 -u build_stock.py --stock .work/stock-extract-qa --fallback-module 'C:\Workdir\OPCamera-port\OPCamera-v1.0.2-8T-9R.zip' --offline --output dist/OPCamera-v1.0.2-oos-stdcpp-recheck.zip
```
Only the additional JAR is read from the fallback module now.
Two non-stock libraries are downloaded from the pinned vendor import;
their exact OEM provenance is still unknown.

## Next task: no-extra-JAR OxygenOS build

There is precedent for removing the additional JAR: previous no-JAR trial
on crDroid passed boot, rear photo and Night JPEG, front preview. No full
regression. See:
`C:\Workdir\OPCamera-port\november\nojar-trial-validation.md`
`build_nojar_trial.py`, `build_nojar_module.py`, `audit_oplus_dependencies.py`
in that same directory. Reuse the exact manifest removal approach, not the
old complete proprietary APKs. The donor JAR contains 508 classes, target
ROM contains 237 (all shared with donor); seven direct references to
donor-only classes in main APK, none PicProc/CameraService. Reflective
references exist. Need verify real call paths; do not assume all ROMs work.

Official OOS inspection did not find a file named oplus-fwk.jar in examined
system/system/framework or system_ext/framework. It is defined as a
Java/AIDL Soong module in custom-ROM hardware/oplus sources. If looking
for an OEM equivalent, inspect actual OOS framework jars and compare
classes, not filenames alone. Do not copy entire stock framework or
replace target ROM framework. Unless a useful OEM equivalent is found,
implement the no-extra-JAR variant as requested.

Suggested next steps:
1. Adapt ONLY stock research builder: remove added uses-library
   com.oneplus.camera.external from main and PicProc manifests;
   regenerate pinned APK entry hashes for these changes. Keep DEX exact.
2. Do not stage system/framework/opcamera-fwk.jar or
   system/etc/permissions/opcamera-library.xml. Retain hidden API whitelist.
   Update boot status expected support paths and strict package framework
   invariant for this variant. Do not weaken stable package validation or
   mutate main templates indiscriminately.
3. Remove fallback CLI requirement and remaining JAR input read for stock
   variant. Validate exact native hashes, signatures, ZIP checksums, and
   no bundled JAR, including all new tests. Build offline from stock cache
   plus pinned vendor cache without reference ZIP or inputs directory.
4. For device testing, isolate a variant based on the original stable APK
   signing key, keep rollback archive and original APKs. Do not expose key
   or password. If necessary use a same-cert test variant with only the
   intended changes. Verify actual active APK and module file hashes, no
   library registration, SELinux Enforcing, 8 cameras, night/photo/video/
   beauty/filter/PDC/48MP and other regressions. Confirm actual camera
   process maps for the stock-derived runtime; shell dlopen alone is not
   enough. Avoid installing locally generated different-cert build.
5. Keep original stable phone installation and public main unchanged until
   validation and explicit approval to promote.

## Current installed device baseline

ADB serial e382c20d, crDroid Android 17, APatch.
Current stable 1.0.2 (112), not a research variant. Verified SELinux Enforcing.
Active libstdc++_vendor.so SHA-256
00946e2e7b747e6d578fe4e8a17451eef875ea7579c0a1714f04acb5a38ea8d9.
Original ROM oplus-fwk.jar SHA-256
ad57186d09a0a1ae57129f4068da1e5db227aedc02c4329bca0fe147ca66ddb2.
Additional module opcamera-fwk.jar SHA-256
6e9a78abd83151df48d5438bf2602a96f7ec2c145b799278fda1f875fc7aafa6.
Stable ZIP:
`C:\Workdir\OPCamera-port\OPCamera-v1.0.2-8T-9R.zip`
SHA-256 450e17730db41dd0d31f5705277c6333098843d6ade39c492b0b83c7f81340c9.
Original rollback APKs in november directory:
OnePlusCamera-nojar-rollback.apk, OnePlusCameraPicProcService-nojar-rollback.apk.
Use same-key adb install -r, no data clearing, restore stable module if
required. Do not test by modifying original system partitions.

Communicate concisely in Polish; report concrete test results and blockers.
