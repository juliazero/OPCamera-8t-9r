# Experimental OxygenOS source migration

Status: research only; the stable build still uses the pinned DerpFest input
manifest. This branch is not a complete independent module build.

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

## Reproduce the research

Use Python 3.12 and dump.erofs 1.9.4 (available in the project's tool cache).
These commands write only into ignored .work directories:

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
- Total exact reconstructed inputs: 62/69.
- The stock PictureProcessing and CameraService APKs have the same entry
  payloads as DerpFest after excluding the original signature entries.
  Container hashes differ; the stable builder has not yet been adapted to
  consume them.
- Main Camera APK: all 12,475 Smali classes are present in both versions.
  Exactly 20 class files differ. Nineteen normalize default field values;
  OPCameraManager changes the default distortion correction flag.
  The 20 standard unified diffs are under patches/oxygenos.
  Applying these and the stable port patches before a single assembly
  produces both final DEX files with exact reference hashes. Assembling the
  intermediate DerpFest-equivalent tree separately does not reproduce the
  original DEX byte layout, so the intermediate hash is only a provenance
  reference.

## Remaining blockers

- Main APK resource paths, compiled XML and resources.arsc differ due at
  least in part to resource recompilation. Manifest xmltree dumps are
  equivalent after dropping line-number annotations. Full semantic resource
  comparison and safe reconstruction have not been completed.
- libAlgoProcess.so and libstblur_capture_api.so are different builds from
  the examined stock files (different executable sections). The alternate
  KB2003 14.0.0.301 and KB2001 14.0.0.601 packages did not provide exact
  matching versions of the seven originally differing ELF files.
- libstdc++_vendor.so is not identical to the official vendor/lib64/libstdc++.so;
  locate its correct origin or build source.
- oplus-fwk.jar is not present under that name in the examined stock
  framework directories. Investigate the custom ROM compatibility
  implementation (e.g. SM8250-Common/android_hardware_oplus/oplus-fwk)
  and its exact revision, rather than copying the full ROM framework.
- No stock-based complete module ZIP or physical-device regression has
  been completed. Do not replace the stable ZIP or change the device
  installation based on this experimental branch.

The main branch, public remote and stable installed module are unchanged.
