# Build validation

## Historical source-build verification

The records below describe earlier builds, not the current hardware test matrix. See the README for current compatibility.

Reference: OPCamera 1.0.2 (versionCode 112). The source-only project was
tested locally on Windows 11 x64, Python 3.12.10, Temurin 25.0.3,
JADX 1.5.7, Android SDK Build Tools 36.0.0 and EROFS tools 1.9.4.

- November donor URL returned HTTP 206 and the exact pinned OTA manifest.
- All seven files originally sourced from October matched their November
  counterparts byte-for-byte; only the November ROM is required.
- The new Ext4 reader reproduced all seven product/system files from the
  original donor partition data through the verified range reader.
- Native EROFS extraction from exact vendor.img and odm.img passed for
  every required file, using dump.erofs --cat.
- 69 unique donor files verified.
- Generated all three APKs from original inputs and the original 14 logical patch groups.
  Every DEX matched the reference hash; all APK entry contents matched
  the stable release. All APKs passed apksigner and zipalign verification.
- Built and validated all 79 module payload entries; all native files
  and module templates matched the stable release before local signing.
  Only the three signed APK containers and SHA256SUMS.txt differ from
  the reference package.
- A separate local signing key was generated for this test. The result
  was not installed on the test phone to avoid conflicting signatures.

Limitations: a complete multi-gigabyte download and extraction run from a
fresh ROM ZIP was not performed for this repository. Existing verified
source data and exact partition images were used, along with a synthetic
full-OTA test for the extraction algorithm. Linux, macOS and the Docker
path have not been run on hardware in this session. CI tests source logic
without donor binaries; they do not prove complete builds on each OS.

See the [README](../README.md) for hardware and root-manager coverage.
A locally signed build should be installed only after
considering signature compatibility with existing camera packages.

## Repeat verification (2026-11-27)

Rebuilt the complete module from the verified original inputs on Windows
using the current repository and host-specific tool caches. The resulting
archive contains 79 validated payload entries plus SHA256SUMS.txt. All
2,419 OnePlusCamera, 1,451 PictureProcessing and 3 CameraService APK entries
matched the stable reference, and all 76 non-APK payloads matched exactly.
The only differing archive entries were the three APK containers (local
signatures) and the corresponding checksum manifest.

Reference stable ZIP SHA-256:
`450e17730db41dd0d31f5705277c6333098843d6ade39c492b0b83c7f81340c9`.
The reference is not included in the repository. Use
`scripts/compare_release.py` with a locally held reference to repeat the
comparison; signatures are verified by the build step, not this comparison.

The original stable module was restored on the OnePlus 8T after temporary
no-JAR and DSP-path experiments. The original signed APKs were restored
without clearing data, and the boot check passed with eight camera devices
and SELinux Enforcing. The original ROM framework and cameraserver hashes
were unchanged. A new complete camera-mode regression was not performed
following this restoration. No experimental no-JAR or ROM-reuse patches
are included in the stable source project.

## Hybrid patch format verification

Migrated the three original Smali patch groups to 26 class-level unified
Diff files, with separate metadata for each DEX. All 26 passed Git's
patch applicability check against the pinned donor disassembly. The
strict built-in reader passed insertion, deletion, context mismatch,
range and path tests. All nine source tests passed. A complete offline
Windows build using the new patch format reproduced all 3,873 APK
entries and all 76 other module payloads exactly. The reference stable
module and the phone installation were not changed.
