# OPCamera for OnePlus 8T / 9R

A port of the original OxygenOS Camera 5.9.84 for supported Android custom ROMs.
It runs as a systemless root module and retains the original camera interface
and device-specific image processing.

[Download the latest release](https://github.com/juliazero/OPCamera-8t-9r/releases/latest) | [Changelog](module/CHANGELOG.md) | [Installation](#installation)

## Compatibility

- OnePlus 8T: tested on crDroid 17.
- OnePlus 9R: supported by the installer, not yet tested on hardware.
- Root: Magisk, APatch and KernelSU.

Android 17 (SDK 37) is required.

Other ROMs may work, but compatibility depends on their camera stack.
SELinux can remain Enforcing.

OxygenOS Gallery is not supported by this port. It may work if installed,
but compatibility is not guaranteed. The camera prefers it when available
and otherwise opens a compatible gallery.

## Installation

### Requirements

- OnePlus 8T / 9R running a supported Android version (see Compatibility above).
- Magisk, APatch or KernelSU (including KernelSU Next).
- **APatch / KernelSU:** install and enable a mounting metamodule with ODM support, such as [Hybrid Mount](https://github.com/Hybrid-Mount/meta-hybrid_mount), then reboot.
- **Magisk:** Kernel OverlayFS support is required. No separate metamodule is needed.
- **KernelSU / KernelSU Next:** disable **Umount modules** in the manager settings and reboot. This global setting also affects other apps using default profiles.

Magic Mount and OverlayFS have been tested successfully with APatch and Hybrid Mount on the OnePlus 8T. Other mounting backends, including VFS, have not been verified.

### Steps

1. Download the latest module ZIP from [Releases](https://github.com/juliazero/OPCamera-8t-9r/releases/latest).
2. Remove any user-installed OnePlus Camera APK or app update, if present.
3. Install the ZIP in your root manager (not in recovery).
4. Reboot.
5. Check the module status in the root manager, then open Camera.

ROM-bundled camera components are replaced systemlessly where supported.
For updates, install the new ZIP over the existing module and reboot.
Reinstall the module after a ROM update to refresh its ROM-derived configuration.

The installer automatically migrates older versions of the module.

### Module status

| Status | Meaning |
| --- | --- |
| [?] Checking... | Startup checks in progress. |
| [✓] Working | Startup readiness checks passed. |
| [✗] Not working | An issue was detected. See `status.log`. |

The installer verifies the extracted package. Startup checks verify mounted files and camera service readiness, not actual photo capture. ROM dependencies are checked for presence, not fixed hashes.

## Troubleshooting

If the camera does not work, check that the required metamodule is enabled and
that the device has rebooted. See `status.log` in
`/data/adb/modules/opcamera_8t_9r/`.

[Report an issue](https://github.com/juliazero/OPCamera-8t-9r/issues) with your
device, ROM build, kernel, root manager, mounting backend, module version and relevant logs.

Disable the module and reboot to restore the ROM's original camera components.

## Building from source

The GitHub Actions **Build OPCamera** workflow builds the module for pull requests and manual runs.
To build locally using the same method, install Python 3.12+ and Java 25 on Linux or Windows
and run:

```sh
python build.py --online-zip
```

The builder fetches the required files from the official OxygenOS 14 (KB2003_14.0.0.603(EX01)) OTA.
The resulting module ZIP is saved in `dist/`. Use the same signing key
for updates; CI test builds are not signed with the release key.

For a signed local build with an existing key, see [local build configuration](docs/BUILDING.md).

[Technical documentation](docs/OXYGENOS-MIGRATION.md) | [Release process](docs/RELEASING.md) | [Module architecture](docs/MODULE.md)
