# Changelog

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
