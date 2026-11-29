OPCamera for OnePlus 8T / 9R
OxygenOS Camera 5.9.84 on Android 17 (SDK 37), ARM64, kona.

Install through APatch, KernelSU or Magisk and reboot. APatch and KernelSU
require an ODM-capable mounting metamodule. Magisk requires kernel OverlayFS.

The module description reports startup status. If it reports a failure,
check status.log in the module directory. Disable the module and reboot
to stop mounting its files. Use the original signing key when updating
installed camera APKs. Application data can be retained.

Verified on a OnePlus 8T running crDroid with APatch Hybrid Mount and
SELinux Enforcing. Magisk 31.1 photo capture and reboot were verified on the 8T.
The 9R and KernelSU still need hardware tests.

See CHANGELOG.md for changes and SHA256SUMS.txt for payload hashes.
