OPCamera for OnePlus 8T / 9R
OxygenOS Camera 5.9.84 on Android 17 (SDK 37), ARM64, kona.

Install through APatch, KernelSU or Magisk and reboot. APatch and KernelSU
require an enabled ODM-capable mounting metamodule. Installation prints a
reminder; actual mounted files are checked after reboot. Magisk requires
kernel OverlayFS.

The module description reports startup status. If it reports a failure,
check status.log in the module directory. Disable the module and reboot
to stop mounting its files. Use the original signing key when updating
installed camera APKs. Application data can be retained.

Verified on a OnePlus 8T running crDroid with APatch Hybrid Mount and
SELinux Enforcing. Magisk 31.1 photo capture and reboot were verified on the 8T.
The 9R and KernelSU still need hardware tests.

The module supplies missing OEM APS libraries and patched camera components.
Unmodified camera libraries and CFR tuning files shared by LineageOS, crDroid
and the tested DerpFest donor are reused from the ROM; their original and
effective SHA-256 hashes are verified at install and boot. Required SPHAL
contexts are still applied. The ROM retains its postprocessing HIDL boundary,
graphics/DSP runtimes, system ABI libraries, kernel drivers and calibration.
A complete runtime regression on LineageOS is still pending.

See CHANGELOG.md for changes and SHA256SUMS.txt for payload hashes.
