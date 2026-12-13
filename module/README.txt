OPCamera for OnePlus 8T / 9R
OxygenOS Camera 5.9.84 on Android 17 (SDK 37), ARM64, kona.

Install through APatch, KernelSU or Magisk and reboot. APatch and KernelSU
require an enabled mounting metamodule with ODM support, e.g. Hybrid Mount.
Magisk requires kernel OverlayFS, but no separate metamodule.

Installation: download ZIP, remove any user-installed OnePlus Camera APK or
app update, install in root manager, reboot and check module status.
Full instructions: https://github.com/juliazero/OPCamera-8t-9r/blob/main/README.md#installation

For KernelSU / KernelSU Next, disable Umount modules in the manager
settings and reboot. Otherwise the system APK may be hidden from app
processes, causing missing icons, labels or startup failures. This global
setting affects other apps using default profiles.

ROM-bundled camera, service and picture-processing APKs in supported
directories are masked systemlessly. Remove user-installed copies or
updates before installing. ROM signature conflicts may require manual
resolution.

The module description reports boot readiness: Checking, Working or Not working.
Checks include live Binder/HIDL services, native files, labels and process mount views.
No camera is opened and capture is not tested. If it reports a failure,
check status.log in the module directory. Disable the module and reboot
to stop mounting its files. Use the original signing key when updating
installed camera APKs. Application data can be retained.

Verified on OnePlus 8T running crDroid with SELinux Enforcing.
Magisk, KernelSU and APatch (with Hybrid Mount) have been tested.
OnePlus 9R still needs hardware validation.

The module supplies missing OEM APS libraries and patched camera components.
Unmodified camera libraries and CFR tuning files are reused from the ROM;
their original and effective SHA-256 hashes are verified at install and boot. All declared SPHAL
dependencies are staged and labelled before mounting. Late bind-mount repair is no longer used.
The mount provider must preserve these contexts and expose the files to camera processes. The ROM retains its postprocessing HIDL boundary,
graphics/DSP runtimes, system ABI libraries, kernel drivers and calibration.

See CHANGELOG.md for changes and SHA256SUMS.txt for payload hashes.
