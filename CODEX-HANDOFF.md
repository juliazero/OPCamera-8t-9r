# Codex handoff — OPCamera OxygenOS migration (2026-11-27)

## Resume here

Repository: `C:\Workdir\OPCamera-source`
Branch: `research/oxygenos-base`
Public stable `main` / `origin/main`: 20ca70fd103c920344ab651e1b2fdf86cd3729fd.
The user authorized publishing the builder changes to the research branch.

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

The single builder uses the official OTA for every proprietary input.
Both main DEX files match the stable reference. The original stock icon and
PNG encodings are retained. See docs/OXYGENOS-MIGRATION.md.

The C++ runtime replacement is now implemented in build.py.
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
The installer allowlist pins the stock replacement hash and also accepts
the known installed hash from the previous stable package.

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

## Current research build

The online and local ZIP modes share the OxygenOS payload manifest and
operation verification. The main and PicProc manifests omit the library
registration, both main DEX hashes are preserved, and the hidden API
whitelist stays in the module.

The artifact to validate is `dist/OPCamera-v1.0.2-oos-official-only-test.zip`.
It is 207,799,440 bytes with SHA-256
`f025cb2d76923145ebb2eefee6f95105b72d435e7dbafe6caf153058249c3793`.
All 77 payload checksums passed. Each of its three APKs passed zipalign
and signature checks and matches the corresponding active APK's signer on
the 8T. The three changed native paths accept the current device hashes in
the generated installer allowlist.
Its proprietary inputs all come from the official KB2003 OTA. The stock
libAlgoProcess.so takes the checked one-byte PDC patch; the stock
libstblur_capture_api.so is used as extracted. The archived vendor-import
build can still be used to isolate native regressions.
An isolated offline build passed with only the source tree, toolchain, and
official stock cache available to the builder.

Reproduce from the stock cache on Windows:

```powershell
Set-Location 'C:\Workdir\OPCamera-source'
py -3.12 -m unittest discover -s tests -v
py -3.12 -u build.py --stock .work/stock-extract-qa --offline
```

Supply separate `--output` when the default ZIP already exists. The
builder accepts `--signing-key` and `--signing-password-file` together to
produce a same-certificate test package. The local default test key differs
from the installed stable APK signer.

## Next device validation

On 2026-11-27 the official-only test ZIP was installed through APatch Hybrid
Mount on the 8T. Camera and PicProc in `/data/app` were replaced together
with `adb install-multi-package -r` before reboot. After reboot, the module
reported PASS with eight cameras and SELinux Enforcing. The three active
APK hashes and the three changed native file hashes matched the test ZIP.
The hidden API configuration is present, and the additional JAR, permission
XML and library registration are absent.

OPCamera subsequently launched and opened multiple cameras. At 20:23:41
the user reported that it closed while changing filters in Auto Photo.
The vendor camera provider exited on SIGPIPE while logical camera 5 was
active. OPCamera received `DEAD_OBJECT` and closed its activity. The same
provider signal recurred at 20:25:18, 20:28:27 and 20:28:45. The latter two
had no active client in the recorded camera event sequence. A later filter
sequence on camera 1 ran through multiple selections and `Empty` without a
restart during that sequence. SIGPIPE had also occurred before the OxygenOS
migration. The code that triggers the signal is unknown. Inspect the
filtered logs in `.work/oos-official-only-camera-2026-11-27-202341.log` and
`.work/oos-official-only-filter-followup-2026-11-27.log` before comparing
against the no-JAR vendor-import build. Device validation remains open.

The 20:33:57–20:35:37 trace used a private tracefs instance with the
`signal_generate` event limited to SIGPIPE and a kernel stack trigger.
During that window the user switched filters in rear Auto Photo. At least
19 filter events were retained, including `Empty`, and camera IDs 5 and 7
switched without a provider restart. The provider remained PID 19918.
The only traced signal was a shell `cat` writing to a closed pipe. The
trace instance was removed automatically. See
`.work/oos-official-only-live-sigpipe.trace` and
`.work/oos-official-only-live-filter-test.log`.

The older `hal-sigpipe-kernel.trace` in the port workspace shows a TCP
send failure (`tcp_sendmsg_locked` via `sendto`) in `BlockingExecuto`,
but it lacks the process ID needed to attribute that thread to the camera
provider. For the next recurrence, correlate the kernel signal stack and
thread-group ID with the provider PID that `init` reports. Avoid pipelines
that close `dumpsys media.camera` early during the measurement.

An older no-JAR trial on crDroid passed boot, rear photo and Night JPEG, and
front preview. For exact coverage see
`C:\Workdir\OPCamera-port\november\nojar-trial-validation.md`.
Keep the public main release in place until device validation and explicit
approval to promote.

## Stable rollback baseline

ADB serial e382c20d, crDroid Android 17, APatch.
The stable baseline before the test install was 1.0.2 (112), SELinux Enforcing.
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
Both rollback APKs matched the active APK hashes before the test install.
The stable installer preflight does not accept the three mounted test
native hashes. For rollback, account for this before invoking the stable
installer. Restore the same-key APKs with data preserved and confirm their
active hashes after reboot. Do not modify original system partitions.

Communicate concisely in Polish; report concrete test results and blockers.
