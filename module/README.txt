OPCamera for OnePlus 8T / 9R
OxygenOS Camera 5.9.84
Android 17 (SDK 37), ARM64, kona.

Requirements
------------
APatch / KernelSU: enable a mounting metamodule with ODM support,
such as Hybrid Mount, and reboot.
Magisk: Kernel OverlayFS support is required. No separate metamodule is needed.
KernelSU / KernelSU Next: disable Umount modules in the manager settings
and reboot. This global setting also affects other apps using default profiles.

Installation
------------
1. Download the latest module ZIP.
2. Remove any user-installed OnePlus Camera APK or app update, if present.
3. Install the ZIP in your root manager (not in recovery).
4. Reboot.
5. Check the module status, then open Camera.

For updates, install the new ZIP over the existing module and reboot.
The installer automatically migrates the old `opcamera_derp17_allinone` module.

Module status
-------------
[?] Checking... - startup checks in progress.
[✓] Working - startup readiness checks passed.
[✗] Not working - check status.log in the module directory.
[!] Mount check inconclusive - inspect status.log and test the camera.

Checks cover package registration, native payload integrity and camera service availability. Native mount mismatches are reported as inconclusive. The checks do not open the camera or take a picture.

Compatibility
-------------
OnePlus 8T has been tested with SELinux Enforcing.
Magisk, KernelSU and APatch (Hybrid Mount) have been tested.
OnePlus 9R and VFS still require hardware validation.

ROM-bundled camera components are replaced systemlessly where supported.
Disable the module and reboot to restore the ROM's original camera components.
ROM signature conflicts may require manual resolution.
All declared SPHAL dependencies are staged and labelled before mounting.
ROM dependencies are taken from the installed ROM without fixed hashes.
The mounting backend must preserve
SELinux contexts and expose the files to camera processes.

Full instructions:
https://github.com/juliazero/OPCamera-8t-9r/blob/main/README.md#installation

See CHANGELOG.md for changes and SHA256SUMS.txt for payload hashes.
