# Changelog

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
