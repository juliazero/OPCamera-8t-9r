# Changelog

## 1.2.4 — 2026-12-29

- Fix front camera portrait blur by restoring stock SenseTime license. ([07ac6c3](https://github.com/juliazero/OPCamera-8t-9r/commit/07ac6c3ffc35f297740406aaa463a1639477d046))

## 1.2.3 — 2026-12-20

- Adapt Pro controls and animate orientation changes. ([d0481ab](https://github.com/juliazero/OPCamera-8t-9r/commit/d0481abb383db812a6cc8441244f59549173603c))
- Modernize camera shortcuts with adaptive Material You icons. ([babc626](https://github.com/juliazero/OPCamera-8t-9r/commit/babc6264a48e1b89725cc68e68bcf2f6fb871e78))

## 1.2.2 — 2026-12-17

- Fix camera handoff between applications by releasing the camera immediately on pause and waiting for system camera availability before reopening the device and starting the preview, replacing the Lens-specific fixed delay.
- Include missing commits in release changelogs. ([4412684](https://github.com/juliazero/OPCamera-8t-9r/commit/441268415aee7669b7b62ed70ba48006ee1f227d))
- Fix camera handoff using system availability callbacks. ([23a6cf0](https://github.com/juliazero/OPCamera-8t-9r/commit/23a6cf0199c8c0f5f0eb18f19a9e1c220ce7ee09))

## 1.2.1 — 2026-12-17

- Migrate CI and release builds to Ubuntu 26.04. ([95aa81e](https://github.com/juliazero/OPCamera-8t-9r/commit/95aa81e867740a90d83484c8f1148d273d61ed82))
- Fix Linux metadata library reproducibility while retaining the verified APK contents. ([5ad2939](https://github.com/juliazero/OPCamera-8t-9r/commit/5ad293992ffb6f38ef58d7e4feffb818ed58b879))
- Restore Google Lens integration with the supported app launcher, hide the icon when required apps are unavailable, fix camera reopening after Lens, and update the monochrome icon. ([d67f3ff](https://github.com/juliazero/OPCamera-8t-9r/commit/d67f3ffc0f5cd58153217ab4539817ac9e008152))

## 1.2.0 — 2026-12-14

- Restore the 1.1.7-based camera compatibility and simplify boot checks. ([edeb255](https://github.com/juliazero/OPCamera-8t-9r/commit/edeb2555e86ae9b67520a14d557128711762e7dc), [a4297b6](https://github.com/juliazero/OPCamera-8t-9r/commit/a4297b622e02dde757e740fb9da865d8f629f581))
- Fix Polish camera initialization messages and the GitHub issue link. ([a4297b6](https://github.com/juliazero/OPCamera-8t-9r/commit/a4297b622e02dde757e740fb9da865d8f629f581))
- Fix APS mounting in application namespaces using the installed ROM dependencies, without fixed ROM hashes or additional APS audits. Verify the extracted package and retain effective mount checks. ([dfd9e52](https://github.com/juliazero/OPCamera-8t-9r/commit/dfd9e521b69602efc37061f6bbc31cd0ee3abc7a))
- Correct update URLs and release version selection after rollback. ([200cbde](https://github.com/juliazero/OPCamera-8t-9r/commit/200cbde136b90712a6c601f83dd750525dfe93b1), [423eff2](https://github.com/juliazero/OPCamera-8t-9r/commit/423eff21d875009ee09b2ba052803f1096b270a4))
- Standardize Python source formatting. ([a1f87c3](https://github.com/juliazero/OPCamera-8t-9r/commit/a1f87c34f911427f5a24a9e41987c0714e8a2273))
- Update installation, module architecture and local build documentation. ([1042cef](https://github.com/juliazero/OPCamera-8t-9r/commit/1042ceff8717fa9882273ec88c0fc1a1e9ce5d8b))

## 1.1.10 - 2026-12-13

- Remove redundant APS/SPHAL-specific boot audits while retaining install-time staging, SELinux labeling, bundled payload integrity and general runtime checks.

## 1.1.9 - 2026-12-13

- Fix ROM compatibility by using dependencies from the installed ROM instead of fixed ROM-specific checksums. Retain bundled payload integrity and mount checks.

## 1.1.8 - 2026-12-13

- Simplify the installer header and mounting requirement message. Add clear installation instructions and a link below the release changelog.

- Stage every declared SPHAL dependency, including both ROM postprocessing HIDL libraries, with verified bytes and labels before mounting. Replace late bind repair with a read-only mount audit, preserve ODM labels in Magisk, and report three-state boot readiness using live Binder/HIDL service checks and process mount views, without opening the camera.

## 1.1.7 — 2026-12-06

- Add window-local outdoor preview brightness using the ambient light sensor in automatic brightness mode. Restore the system preference when the camera loses focus; respect power saving, thermal status and existing window overrides.

- Check WRITE_SETTINGS access before optional OEM auto-brightness and HDR brightness writes. Keep the actual write result; avoid permission exceptions without granting new privileges.

- Leave global foreground and background CPU-set management to Android instead of the legacy CHI camera CPU-set writer. Preserve the existing semaphore and lock protocol; no SELinux or cpuset permission changes.

## 1.1.6 — 2026-12-04

- Validate lens-distortion modes against Camera2 characteristics. Restore FAST ultra-wide preview correction on the supported OnePlus logical camera using the existing CHI crop adapter, retain native APS correction for stills, and handle the legacy HAL missing request-key declaration.

- Prefer OxygenOS Gallery when available; fall back to the system gallery review action and then the standard viewer. Preserve secure camera handling.

- Avoid dumping the legacy camera HAL during boot: a closed dumpsys pipe can terminate the provider with SIGPIPE. Check Binder registration instead; the app validates the complete camera list.

- Keep the camera activity open while the provider finishes enumeration and retry the camera-list check instead of closing after the startup timeout.
- Show a delayed initialization message after 1.5 seconds while the camera list is pending. After 30 seconds, display a failure message and an offline QR code and clickable link to GitHub Issues.
- Display a failure message rather than immediately closing the activity after a camera device error.

## 1.1.5 — 2026-12-02

- Validate bundled native replacement files rather than requiring exact hashes of the ROM files they replace. Keep checks for dependencies supplied by the ROM and verify effective mounts after boot.
- Retry camera enumeration on the camera-device dispatcher when the provider is not ready after boot. Wait for a stable camera ID list, avoid caching an empty list, and cancel pending retries when the camera manager is released.

## 1.1.4 — 2026-12-02

- Detect ROM-bundled camera, camera service and picture-processing APKs by package name and mask their original directories systemlessly. Preserve replacement masks on module updates; remove user-installed APKs or updates before installation.

## 1.1.3 — 2026-12-01

- Restore the native settings tile in the expanded capture modes panel and shorten Polish PRO controls and dial labels to Auto.
- Explicitly install the settings navigation icon and match its color to the title in light and dark themes.
- Add reusable local build profiles, configurable signing aliases and early stock-cache verification.

## 1.1.2 — 2026-12-01

- Build the app-local camera metadata library from pinned Android 17 AOSP sources using NDK r29 for both the camera and picture-processing APKs. Keep all other bundled native libraries.
- Read actual skin temperature from the OEM thermal helper when available, otherwise discover the skin-therm or skin-therm-usr thermal zone by name, retaining existing thermal thresholds and SELinux permissions.

- Submit the optional OEM battery/skin temperature request only when advertised by the active camera. Read battery temperature through Android battery broadcasts, check flash sensor availability, and retain thermal flags when the OEM skin-temperature helper reports an unavailable reading.

- Check whether the OEM gallery provider exists before accessing its private media flags, retaining the original MediaStore fallback. Cache missing Qualcomm BoostFramework support and correct the reflective performance-lock release argument count.

- Center settings toolbar navigation and align title glyphs optically with the back arrow.
- Request 192 kb/s stereo AAC at 48 kHz. Stage verified ROM-derived kona and vendor AAC encoder caps without bundling or changing unrelated media profiles; check effective overlays at boot. Unknown profiles remain unchanged.

## 1.1.1 — 2026-11-30

- Reuse 29 unchanged camera libraries and tuning files verified against supported custom ROMs. Validate original ROM hashes independently of existing module overlays and recheck effective files after reboot. Preserve required SELinux contexts and native compatibility patches.

- Restore the legacy camera project ID file from the device's actual bootloader project ID when available; verify its effective mount and apply scoped SELinux labeling for DarkSight/HDR project detection.
- Increase standard ZIP Deflate compression to level 9.

- Complete the missing OEM APS payload from the pinned OxygenOS OTA and retain camera-specific compatibility patches. Preserve the ROM postprocessing HIDL boundary and shared system/GPU/DSP runtimes. Match four existing SDSPRPC symbol-version compatibility edits; check all staged files and effective mounts.

- Prefer the explicit KernelSU installer marker when compatibility flags overlap. Warn about differing auxiliary ROM libraries instead of rejecting them; retain strict staged payload and critical HAL checks.

- Avoid false installation failures on KernelSU and APatch by replacing the fixed metamodule path check with a requirement reminder. Effective mounts are still verified after reboot.

## 1.1.0 — 2026-11-29

- Restore OEM camera identity in session and capture metadata for all eight camera devices. This restores the original HDR preview frame handling and native filter processing.
- Remove redundant software preview filter, selfie mirror, night, portrait and white balance workarounds; retain lens distortion correction, UI improvements and core Android compatibility patches.
- Known limitation: fast filter scrolling can show older frames briefly due to camera pipeline latency. No experimental debounce, LUT diagnostics or queue changes are included.

## 1.0.6 — 2026-11-29

- Fixed live filter previews in Super Macro mode using the software renderer.
- Keep the gallery processing indicator visible during 48 MP captures.

## 1.0.5 — 2026-11-29

- Unified photo and video thumbnail processing: display the progress ring
  while saving, then animate the final thumbnail without an intermediate preview.
- Hide the gallery immediately when recording starts; show progress only
  when the video is being finalized.
- Enable lens distortion correction by default without overriding saved preferences.
- Restore ten missing APS libraries from official OxygenOS, including SuperNight.
- Require declared APS/SPHAL libraries during installation and boot checks.

## 1.0.4 — 2026-11-29

- Fixed a crash after taking a photo with Magisk when module SELinux rules
  were not loaded because preinit storage was unavailable.
- Added an animated processing ring around the gallery thumbnail until the
  final photo is ready.
- Restored the missing low-light HDR library from official OxygenOS.
- Tested photo capture and hardware JPEG encoding after reboot on the 8T
  with Magisk 31.1 and SELinux Enforcing.

## 1.0.3 — 2026-11-28

- Added update checks in APatch, Magisk and KernelSU.
- The module ID is now `opcamera_8t_9r`. If you're switching from the old ID,
  install the ZIP once and reboot. The installer disables the old module.

## 1.0.2 — 2026-11-27

- Brought OnePlus Camera to Android 17 for the 8T and 9R. Tested on the 8T.
- Improved selfie filters, preview smoothing and mirroring. Restored portrait
  video and stronger video stabilization.
- The builder uses official OxygenOS. It can fetch the required files or
  read a local OTA ZIP. The module no longer bundles an extra framework JAR.
