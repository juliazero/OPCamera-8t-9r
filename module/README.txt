OPCamera 1.0.2 — OnePlus 8T (kebab) / OnePlus 9R (lemonades)
OxygenOS Camera 5.9.84 for Android 17 (SDK 37), kona, ARM64.

Installation:
Install the ZIP through Magisk, KernelSU or APatch Manager, not recovery.
APatch and KernelSU require an active ODM-capable mounting metamodule.
Magisk requires kernel OverlayFS for its read-only ODM/lib64 fallback.
Reboot after installation. Keep only one competing camera module enabled.
The module ID is retained for in-place upgrades; app data is not erased.
Only recognized native blob hashes are accepted. An incompatible ROM is
rejected rather than replacing unknown HAL binaries.
If an older user APK update is active, remove only that update if necessary
to activate the system APK. Do not clear application data.

Health status:
The description reports Waiting for reboot, Checking, Working, or Not working.
Working confirms the startup checks, not every capture mode. Inspect status.log,
props.log, aps-compat.log and odm.log (Magisk only) in the module directory.
Disable the module and reboot for rollback.

Compatibility:
Hardware-tested on OnePlus 8T with Android 17/crDroid and APatch/Hybrid Mount.
OnePlus 9R, Magisk and KernelSU are supported by the installer but have not
been independently hardware-tested. Strict native compatibility checks remain.
SELinux stays Enforcing. No replacement of ROM-owned cameraserver or core
Android framework. The OEM shared library is additive. Hardware JPEG rules
apply to the priv_app_36 domain. Aperture remains installed.

See CHANGELOG.md for the cumulative changes from the original donor APKs
and native files. SHA256SUMS.txt contains all payload checksums.
Proprietary OnePlus/Qualcomm binaries: redistribution rights not verified.

