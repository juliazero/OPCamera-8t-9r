# Experimental OxygenOS source migration

Status: complete mixed-source experimental build, with two remaining local
compatibility inputs. The stable main branch still uses the original pinned
DerpFest source manifest. No device regression has been performed for this
experimental ZIP.

## Official donor

- OnePlus 8T EEA, KB2003_14.0.0.603(EX01), Android 14.
- The exact 5,145,580,524-byte OTA URL, manifest digest and stock file hashes
  are pinned in `oxygenos-sources.json`.
- All 66 located files were extracted using HTTP 206 ranges, a temporary
  sparse EROFS image and hash-checked full OTA operations. Their final file
  hashes match the manifest. The compressed operation cache for 603 was
  284,186,232 bytes at the end of the extraction audit (not total traffic;
  small metadata requests and repeated attempts are not included).
- Verified original signatures of all three stock APKs with apksigner.
  Camera 5.9.84, PictureProcessing 5.9.10, CameraService 2.4.4.

## Reproduce the experimental build

Python 3.12+ and the same pinned toolchain as the stable build are required.
The stock builder selectively fetches required official OxygenOS files and
two separately pinned upstream vendor libraries; it does not download the
DerpFest ROM. For the two remaining compatibility inputs, supply either a
local stable module ZIP or an input directory:

```sh
python build_stock.py --fallback-module /path/to/OPCamera-v1.0.2-8T-9R.zip
```

Alternatively use `--fallback /path/to/compatibility-inputs` with these
two exact input paths:

- `system/system/framework/oplus-fwk.jar`
- `vendor/lib64/libstdc++_vendor.so`

Every file is checked against its reference SHA-256. Existing local stock
files can be supplied via `--stock`; the pinned upstream cache via
`--upstream`. For an offline build with populated caches, add `--offline`.
The generated module is named `OPCamera-v1.0.2-oos-test.zip`. Local signing
keys are not compatible with an existing differently signed installation.

For independent extraction and reconstruction:

```sh
python -m scripts.stock_extract --erofs /path/to/dump.erofs
python -m scripts.stock_native .work/oxygenos-files
python -m scripts.stock_dex .work/oxygenos-files/my_product/priv-app/OnePlusCamera/OnePlusCamera.apk
```

The extraction command accepts repeatable `--only` path substrings. It
rejects servers that do not honor byte ranges, unexpected payload manifests,
operation checksum mismatches and unexpected extracted file hashes. It is
currently tested on Windows only; sparse-image allocation and tool behavior
on Linux and macOS have not been independently tested. The pinned EROFS
layout is supported; this is not a general-purpose EROFS parser.

## Verified conversion

Of the original 69 donor inputs:

- 55 stock files are byte-identical.
- Five ELF files are converted to their exact DerpFest equivalents using
  copy/fill/literal deltas: libaiboost.so, libaiboost_hexagon.so,
  com.qti.chi.override.so, libaps_frame_registration.so, libyuv2.so.
  These patches contain only 2,963 literal replacement bytes combined,
  with the rest copied from verified stock inputs or generated padding.
- Two small permission XML files are reproduced as explicit text
  configuration. Both hashes match the reference.
- Two additional native inputs, libAlgoProcess.so and
  libstblur_capture_api.so, are available from the independently pinned
  SonalSingh18/android_vendor_oneplus_sm8250-common vendor import at
  commit 87e9d4669d6cfd5fea52de8eecbd6b5e0227db7e. Both downloads were
  verified against the reference SHA-256; the commit message does not
  identify the original firmware source. They are NOT from the examined
  official OxygenOS packages.
- All three original stock APKs can now be used directly, with original
  signature entries removed and the stable changes reapplied. All 1,451
  PictureProcessing and three CameraService ZIP entries match the stable
  reference exactly.
- Main Camera APK: all 12,475 Smali classes are present in both versions.
  Exactly 20 class files differ. Nineteen normalize default field values;
  OPCameraManager changes the default distortion correction flag.
  The 20 standard unified diffs are under patches/oxygenos.
  Applying these and the stable port patches before a single assembly
  produces both final DEX files with exact reference hashes. Assembling the
  intermediate DerpFest-equivalent tree separately does not reproduce the
  original DEX byte layout, so the intermediate hash is only a provenance
  reference.
- The main camera's final manifest, DEX files, native APK entries and
  other non-resource entries are all exactly identical to the stable APK.
- A resource audit mapped XML by resource ID and configuration. The 1,240
  different compiled XML files had three semantic differences: the
  recording button shape, the removed distortion preference, and a
  monochrome adaptive launcher icon. The first two are reproduced by
  small binary XML patches on the original stock files. A separate
  resource table patch reproduces 44 changed color values. Normalized
  aapt2 resource dumps then agree except for the added monochrome icon.
- Stock launcher images and original nine-patch PNG encodings are
  intentionally retained. The modified launcher graphics and extra
  monochrome drawable are not bundled or reconstructed. No proprietary
  full resource files are stored in Git.

## Complete build validation

On Windows, all three rebuilt APKs passed apksigner and zipalign -P 16
verification. The complete module ZIP contains 79 validated payload entries.
Compared to the stable ZIP, every non-APK entry is identical except
module.prop (experimental version) and SHA256SUMS.txt. The main APK has
the same non-resource entries and different resource file representations.
It is not a bit-identical copy of the stable main APK.

Verified test build SHA-256:
57c71050e8c41478a0de3cfbd8c5dfde51db73b9c15659af54a74cba25e47fb6
(207,860,813 bytes; local signing key).

## Remaining blockers

- libstdc++_vendor.so is not identical to the official vendor/lib64/libstdc++.so.
  The custom-ROM vendor compatibility implementation needs to be sourced
  or independently built and validated.
- oplus-fwk.jar is not present under that name in stock. The
  oplus-kona/android_hardware_oplus and SonalSingh18/android_hardware_oplus
  source trees define an installable oplus-fwk Java library built from
  Java/AIDL using Soong. The correct source revision and build environment
  still need to be established. Do not replace the target bootclasspath.
- An optional selective retrieval trial for those two inputs from the
  pinned Google Drive DerpFest OTA was rejected with HTTP 200 HTML for
  the manifest range. No automatic full-ROM fallback was added.
- The alternate KB2003 14.0.0.301 and KB2001 14.0.0.601 packages did not
  provide exact matches for the originally differing native files.
- The new stock build is experimental. Physical-device regression,
  cross-platform validation, and fully official/independently built
  compatibility inputs are still pending.

The stable main branch, public remote and installed module are unchanged.
