# OPCamera for OnePlus 8T / 9R

Build and install OxygenOS Camera 5.9.84 on Android 17 custom ROMs.
Tested on OnePlus 8T with crDroid and APatch Hybrid Mount. The installer
also supports OnePlus 9R, KernelSU and Magisk. Those combinations still
need hardware validation.

## Build

Python 3.12 or newer is required. The builder reuses or downloads its
tools and uses the official OxygenOS **KB2003_14.0.0.603(EX01)** full OTA.
Full extraction and packaging have been tested on Windows.

Fetch only the necessary byte ranges:

```sh
python build.py --online-zip
```

Or use the same [official OTA ZIP](https://gauss-opexcostmanual-sg.allawnofs.com/remove-321c974e5931c5438d3cf3b7104102ac/component-ota/24/10/09/c6654c8a15d7487bb5a5c87708ad46af.zip) from disk:

```sh
python build.py --local-zip "/path/to/oxygenos.zip"
```

Add `--offline` to use cached or locally supplied tools with the local
ZIP. A complete extracted cache also supports `--offline` on its own.
Use `--help` for tool paths, signing options and an alternative output path.

Output is `dist/OPCamera-v1.0.2-oos-official-only-test.zip`. Keep the
local signing key in `.keys/` for future APK updates. To upgrade an
existing installation, use its original signing key.

## Install

Install the module ZIP through your root manager and reboot. APatch and
KernelSU require an ODM-capable mounting metamodule. Magisk requires
kernel OverlayFS. The module status in the manager reports the result of
startup checks.

[Changelog](CHANGELOG.md) · [OxygenOS build notes](docs/OXYGENOS-MIGRATION.md)
