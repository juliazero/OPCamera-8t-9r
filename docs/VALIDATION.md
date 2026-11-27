# Build validation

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
- Generated all three APKs from original inputs and 14 patch files.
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

Hardware functionality and root-manager limitations are documented in
CHANGELOG.md. A locally signed build should be installed only after
considering signature compatibility with existing camera packages.
