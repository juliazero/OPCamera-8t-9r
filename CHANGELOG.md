# Changelog

## Unreleased

- Changed the module ID to `opcamera_8t_9r`. Installation disables the old
  `opcamera_derp17_allinone` module and any pending update before reboot.

## 1.0.2 — 2026-11-27

Cumulative changelog for the complete OPCamera port, from the original donor APKs
and camera blobs to the final 1.0.2 release (versionCode 112). This describes
changes retained in the release, rather than every temporary diagnostic patch.

Target: OnePlus 8T (kebab) and OnePlus 9R (lemonades), Android 17 (SDK 37),
ARM64, Qualcomm SM8250/SM8250-AC (kona).

### Initial port and Android compatibility

- Ported OxygenOS Camera 5.9.84, PictureProcessing 5.9.10 and CameraService
  2.4.4 from the October 9, 2026 donor ROM. Native dependencies were sourced
  from the October and November donor builds.
- Re-signed all three APKs with a common port certificate and aligned their
  ZIP contents. Original package names are preserved.
- Removed the system shared UID declaration from OnePlusCameraService so that
  it can be installed with the port certificate.
- Registered the original, unmodified OEM support JAR as the
  `com.oneplus.camera.external` shared library; added the corresponding
  uses-library declaration to PictureProcessing.
- Added the original camera permission XML files and app-scoped hidden API
  allowlist for the camera and PictureProcessing packages.
- Declared OpenCL, CDSP FastRPC and ADSP FastRPC as optional native libraries
  in OnePlusCamera.apk to expose the existing vendor runtimes through Android
  linker namespaces.
- Bundled missing OEM processing dependencies and their matching camera
  configuration/model files, including the HTA runtime, SNPE, ArcSoft,
  segmentation, SuperSensor, bokeh, watermark, vivid-effect and JPEG
  dependencies where required.
- Merged the camera package into the existing auxiliary/privileged camera
  package properties without replacing other entries.
- Preserved the ROM's existing camera app, app data, camera service executable,
  core Android framework, and device identity.

### Camera application

#### Photo capture, resolution and image processing

- Restored working auxiliary-camera access and OEM processing on the target
  ROM, including main, ultrawide, macro and portrait capture.
- Restored the rear 48 MP QCFA pipeline through a narrowly scoped CHI
  sensor/stream selection fix. Verified an 8000 x 6000 JPEG.
- Restored hardware JPEG processing and the necessary APS service dependencies.
- Preserved Pro RAW/DNG capture and the original multiframe processing paths.
  Verified 4000 x 3000, 16-bit CFA DNG and corresponding JPEG output.
- Corrected the selfie mirror metadata type from Integer to Byte, selected the
  actual SM8250 enable_Mirror vendor tag and read the user's mirror preference
  when preparing requests and processing decisions.
- Applied the selected mirror setting to APS processing and postview, so the
  saved selfie and thumbnail follow the same preference.
- Updated the thumbnail from the final decoded file rather than retaining
  the temporary postview when final media becomes available.
- Prevented premature gallery navigation while a new photo is temporary,
  pending or still being saved; allow opening the final published MediaStore
  item once it is ready.
- Adjusted capture-mode top-hint setup and camera-wide settings application.

#### Ultrawide lens correction

- Restored the wide-lens correction preference in camera settings and placed
  it between Grid and Watermark.
- Applied the correction preference to the appropriate camera paths.
- Restored actual HAL calibration tag mappings for cameras 2 and 5:
  UltraWideInfo and PDC.algo.calibration.
- Enabled the APS portrait distortion correction (PDC) processing unit when
  explicitly selected, retaining its original calibration and zoom checks.
- Separated preview and still-capture distortion mode handling: preserve
  standard RAW/capture routing for logical camera 5 while enabling FAST
  correction in preview.
- Restored the expanded sub-1x crop in CHI-owned request metadata when Android
  clamps it to the full active array with distortion correction enabled.
  The change is restricted to logical camera 5, valid vendor zoom scale,
  FAST/HIGH_QUALITY mode and the expected 8000 x 6000 crop.
- Verified ultrawide physical sensor selection and successful APS PDC
  processing with real 256-byte sensor calibration, as well as bypass when
  correction is disabled. User confirmed the visible preview difference.
  No synthetic calibration coefficients are used.

#### Pro mode

- Fixed manual white balance by sending Qualcomm partial manual WB mode and
  color-temperature metadata to preview and still-capture requests.
- Restored automatic WB when switching back to Auto.
- Verified manual temperatures of 2520 K and 7500 K, preview metadata,
  manual JPEG white balance and return to automatic mode.

#### SuperNight and DSP compatibility

- Fixed corrupted rectangular regions in SuperNight output by using the
  matching donor ODM HTA DSP skeleton in the vendor RFSA search path.
- Fixed remaining radial color corruption by requesting standard RAW rather
  than IdealRaw in the SuperNight capture wrapper.
- Retained original lens shading correction, multiframe fusion, AI denoising
  and subsequent processing; no artificial success codes or algorithm bypass.
- Added process-local DSP_LIBRARY_PATH and ADSP_LIBRARY_PATH initialization
  before PictureProcessing starts APS, extracting five matching DSP assets
  to its private files/opcamera_rpc directory:
  - libarc_hta_driver_skel.so
  - libarcsoft_hdrplus_hvx_skel.so
  - libdspCV_skel.so
  - libfastcvadsp.so
  - libhta_dsp_skel.so
- Eliminated the observed repeated FastRPC Bad file descriptor and
  apps_std_fopen failures during tested night captures (205 -> 0 and 5 -> 0
  respectively). The original secure DSP shell fallback remains delegated
  to the vendor FastRPC daemon.
- Verified successful HTA initialization/inference, HVX processing and
  ARC_SN_Process on the main and ultrawide cameras.

#### Portrait, video and NightVision

- Fixed portrait depth-map rotation and single-channel scaling in the native
  bokeh library.
- Guarded failed AI segmentation initialization and prevented execution on an
  uninitialized segmentation engine.
- Disabled the incompatible SNPE initialization cache in the APK's
  libaiseg.so; retained the existing segmentation algorithms.
- Restored native OpenCL/FastRPC dependency access for DSP video portrait
  instead of forcing a GPU or CPU fallback. Measured DSP inference around
  14-15 ms and 1080p recording around 30 fps.
- Fixed NightVision buffer caching at the HAL and CHI layers: appropriate CPU
  read/write usage for eligible encoder streams and cacheable flags for the
  affected internal pipeline links and buffer pools. Protected streams and
  unrelated pipelines retain their original flags.
- Restored original libnightvision.so and com.oneplus.node.preview_nv.so
  contents, including the original CPU affinity behavior; experimental
  affinity and copy optimizations are not shipped.
- Verified NightVision processing and approximately 30 fps recording,
  with the original buffer synchronization retained.

#### Front-camera beauty and filters

- Restored the original OEM front-preview beauty graph by exposing the
  required face-beauty capability/session metadata in the HAL and selecting
  the OEM graph in CHI only for an explicitly opted-in front session.
- Added the front live-preview session request to the app. No global
  camera-client identity spoofing or cameraserver modification.
- Restored native ArcSoft preview processing. Beauty level 0 bypasses the
  effect; increased the three preview smoothing strengths (feature 201)
  to 15 / 30 / 50 instead of 0 / 5 / 20.
- Kept the original still-image beauty preset table and picture-processing
  behavior unchanged by the preview strength adjustment.
- Restored the application Polarr filter path for the front photo preview
  and the existing application preview/video encoder path for camcorders.
- Fixed the crash caused by registering or closing a preview-filter handle
  while preview was active. Retain one front preview-filter registration
  for the lifetime of the camera core; use a texture copy for disabled/empty
  filters and preserve the original video encoder filter lifecycle.
- Fixed doubled front-photo preview filtering after restoring the OEM graph:
  disable the native preview filter when the application renderer owns the
  front photo preview. Keep still-capture filter metadata and APS processing
  unchanged. Video retains its existing behavior.
- Verified filter changes, monochrome output, return to None, JPEG capture,
  video recording and playback. The final transition fix was accepted by
  the user after visual testing.

### Native binary changes retained in the release

The following eight native payloads differ from the corresponding original
vendor donor files. The list is based on byte-for-byte comparison, not on
intermediate build names.

| File | Final change |
| --- | --- |
| `vendor/lib64/hw/camera.qcom.so` | NightVision encoder-stream usage/internal buffer cache fixes; front beauty capability and available session-key metadata. |
| `vendor/lib64/hw/com.qti.chi.override.so` | QCFA sensor/stream selection, NightVision pipeline link cache flags, guarded ultrawide crop restoration, explicit front OEM preview graph selection. |
| `vendor/lib64/libAlgoProcess.so` | Allow the selected APS PDC operation independently of the HAL distortion-correction mode, preserving calibration checks. |
| `vendor/lib64/libaps_frame_registration.so` | ELF program-header compatibility repair and correct C++ symbol-version dependency on libstdc++_vendor.so rather than libstdc++.so. |
| `vendor/lib64/libyuv2.so` | ELF program-header compatibility repair (add mapped PT_PHDR); image-processing code unchanged. |
| `vendor/lib64/libop-bokeh.so` | Correct depth-map orientation, dimensions and single-channel scaling. |
| `vendor/lib/rfsa/adsp/libhta_dsp_skel.so` | Replaced the incompatible vendor copy with the exact donor ODM DSP skeleton. |
| `vendor/lib64/camera/components/com.oneplus.node.preview.so` | Three preview smoothing preset values changed; snapshot preset table untouched. |

The remaining 50 entries in the 58-file native checksum allowlist match the
corresponding extracted donor files. Native APK content changes are listed
below separately.

### APK payload audit

Compared against the original October donor APKs:

- OnePlusCamera.apk: modified AndroidManifest.xml, classes.dex,
  classes2.dex and lib/arm64-v8a/libaiseg.so. Other retained APK payload
  entries match the donor. Removed build/signing-related META-INF entries
  during repackaging.
- OnePlusCameraPicProcService.apk: modified AndroidManifest.xml and classes.dex,
  added the five DSP assets listed above.
- OnePlusCameraService.apk: modified AndroidManifest.xml only, apart from
  re-signing.
- The donor OEM support JAR is byte-identical to the original oplus-fwk.jar.

The main APK method-level audit identifies changes in OnePlusBlurPreview,
AbstractCaptureMode, OPCamera2CoreImpl, OPFilterCameraImpl, OPMirrorCameraImpl,
OPNightCameraImpl, OPWhiteBalanceControlCameraImpl, OPCameraManager,
Camera2CoreImpl, SettingsFragment and ThumbnailIconImpl.

### Module packaging, installation and security

- Consolidated the initial app, blob, APS compatibility and hardware JPEG
  modules into one installable systemless module; retained its established
  ID for in-place upgrades.
- Directly integrated the final native patches into the overlay rather than
  shipping duplicate unpatched/patched files.
- Added installation paths for Magisk, KernelSU and APatch. APatch and
  KernelSU require an active ODM-capable mounting metamodule, without
  recommending a specific implementation. Magisk uses a read-only ODM
  OverlayFS fallback where needed.
- Restrict installation to supported 8T/9R device identifiers, kona and
  Android 17; prioritize explicit model IDs on unified ROMs.
- Added strict SHA-256 checks for staged native files and recognized existing
  native binaries; reject incompatible ROM blobs and conflicting legacy modules.
- Fixed directory-specific SELinux file contexts for vendor HAL and camera
  configuration directories, with an SP-HAL label fallback for required
  vendor dependencies.
- Retained the three hardware JPEG access rules for the priv_app_36 domain:
  camera postprocessing service lookup and bidirectional Binder access to
  hal_camera_default. These grants are domain-wide, not exclusive to OPCamera.
- SELinux remains Enforcing. No replacement of ROM-owned cameraserver,
  framework.jar, services.jar, boot classpath or other core system binaries.
  The separate OEM shared JAR is additive.
- Renamed OEM support files to opcamera-library.xml, opcamera-hiddenapi.xml
  and opcamera-fwk.jar; updated the library mapping and preserved its bytes.
- Clear only the camera's parsed package cache on install. Do not clear
  application data; preserve Aperture and other camera apps.
- Added a boot-time health check and dynamic English module description:
  [?] Waiting for reboot, [?] Checking..., [✓] Working, or
  [✗] Not working. Check status.log. Check mounted native/OEM files,
  effective APKs, SELinux, the beauty-zero property and camera enumeration.
  This is a startup health check, not a continuous monitor or a functional
  test of every capture mode.
- Added root-level CHANGELOG.md, complete payload SHA256SUMS.txt,
  versionCode 112, and final author attribution.
- Keep module disable/reboot as the rollback path; no physical system or
  vendor partition is overwritten.

### Validation and limitations

- Hardware regression testing on OnePlus 8T KB2003, Android 17/crDroid,
  APatch with Hybrid Mount, SELinux Enforcing. Successful installation and
  full reboot; mounted native and APK hashes verified, eight camera devices
  enumerated and Working status confirmed.
- Tested rear main/ultrawide/2x/macro, front photo, front/rear portrait,
  SuperNight, Pro/manual WB, 48 MP, RAW/DNG, Panorama, photo flash,
  selfie mirror, timer, aspect ratios, gallery, front filters, video,
  time-lapse, slow motion, NightVision, and the available tested 1080p/4K
  frame-rate and aspect-ratio combinations.
- User also confirmed motion stabilization, video portrait bokeh, front
  preview smoothing and the final front filter transitions.
- Some settings were checked for correct toggling, not calibrated image
  quality. Long-duration preview power/performance was not benchmarked.
  Final installer-only and documentation changes do not modify camera
  binaries.
- OnePlus 9R installation is enabled subject to the same strict native
  compatibility checks; physical 9R, Magisk and KernelSU installations
  have not been independently hardware-tested. Do not equate shared
  device support with compatibility of every ROM.
- Proprietary OnePlus/Qualcomm binary redistribution rights are not verified.

### Development history

- 0.1.x: initial APK port, native linker/ELF compatibility, APS/HTA
  dependencies, hardware JPEG, consolidated module, selfie mirror and
  thumbnail fixes, portrait depth/segmentation, calibration/PDC, QCFA
  and NightVision/DSP work.
- 1.0 / 1.0.1: final native fixes consolidated into the overlay, strict
  native hash checks, root-manager installation paths, SELinux labels
  and settings order.
- 1.0.2 prereleases: ultrawide preview crop, manual WB, SuperNight RAW/HTA,
  front filters, private FastRPC DSP paths, native front beauty and
  gallery readiness.
- 1.0.2 stable: preview beauty strengths, persistent front filter lifecycle,
  single-renderer front photo preview, final boot status, packaging,
  naming and compatibility checks.

Withdrawn experiments are excluded: ROM-specific cameraserver or framework
replacements, forced RAW sizes and diagnostic dumps, artificial camera
identity/feature overrides, temporary NightVision CPU affinity/copy changes,
and unrelated face-detection experiments.

