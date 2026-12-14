# OxygenOS source build

The builder uses the official OnePlus 8T EEA OTA
`KB2003_14.0.0.603(EX01)`. Both `--online-zip` and `--local-zip` use the
same pinned manifest, per-operation checksums and per-file SHA-256 values.
The online reader requests HTTP 206 ranges. The local reader seeks into
the stored `payload.bin` in the supplied ZIP. Both materialize only the
EROFS ranges needed to extract and verify the inputs.

Three stock APKs are patched, aligned and signed locally. The main camera
DEX matches the validated port. Stock launcher artwork remains in use.
Camera and PictureProcessing omit the additional shared library declaration.
The module preserves the target ROM framework and the camera hidden API
allowlist.

The builder applies the existing one-byte PDC patch to the official
`libAlgoProcess.so`, uses the stock `libstblur_capture_api.so` as extracted,
and changes the stock C++ runtime SONAME to `libstdc++_vendor.so`.
The installer verifies the current package against its own manifest. ROM-provided dependencies are checked for presence; historical native hashes are not accepted as replacement preimages.
These inputs and patches are listed in `oxygenos-sources.json`.

The equivalent OxygenOS test payload passed APatch startup checks on a
OnePlus 8T with eight cameras and SELinux Enforcing. The camera opened
and switched lenses. Testing also observed intermittent vendor camera
provider restarts.

The Windows build was verified end to end in both modes. The online test
used the official server. The offline test used a sparse ZIP fixture
containing the official metadata and all operation bytes needed by the
builder, with an empty operation cache. Both builds verified 77 module
files and all three APKs. Every APK entry and native payload file matched
between the two builds and the build tested on the 8T.

For the standard build, signing and installation commands, see the
[README](../README.md).
