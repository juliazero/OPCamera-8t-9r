OPCamera for OnePlus 8T / 9R
OxygenOS Camera 5.9.84 on Android 17 (SDK 37), ARM64, kona.

Install through APatch, KernelSU or Magisk and reboot. APatch and KernelSU
require an enabled ODM-capable mounting metamodule. Installation prints a
reminder; actual mounted files are checked after reboot. Magisk requires
kernel OverlayFS.

For KernelSU / KernelSU Next, disable Umount modules in the manager
settings and reboot. Otherwise the system APK may be hidden from app
processes, causing missing icons, labels or startup failures. This global
setting affects other apps using default profiles.

ROM-bundled camera, service and picture-processing APKs in supported
directories are masked systemlessly. Remove user-installed copies or
updates before installing. ROM signature conflicts may require manual
resolution.

The module description reports startup status. If it reports a failure,
check status.log in the module directory. Disable the module and reboot
to stop mounting its files. Use the original signing key when updating
installed camera APKs. Application data can be retained.

Verified on OnePlus 8T running crDroid with SELinux Enforcing.
Magisk, KernelSU and APatch (with Hybrid Mount) have been tested.
OnePlus 9R still needs hardware validation.

The module supplies missing OEM APS libraries and patched camera components.
Unmodified camera libraries and CFR tuning files are reused from the ROM;
their original and effective SHA-256 hashes are verified at install and boot. Required SPHAL
contexts are still applied. The ROM retains its postprocessing HIDL boundary,
graphics/DSP runtimes, system ABI libraries, kernel drivers and calibration.

See CHANGELOG.md for changes and SHA256SUMS.txt for payload hashes.
