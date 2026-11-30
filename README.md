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

Output is `dist/OPCamera-v<version>-8T-9R.zip`. The version and version
code come from [`module/module.prop`](module/module.prop). Keep the local
signing key in `.keys/` for future APK updates. An existing installation
requires its original signing key.

## Install

Install the module ZIP through your root manager and reboot. APatch and
KernelSU require an enabled ODM-capable mounting metamodule. The installer
prints a reminder without assuming a specific metamodule layout; startup
checks verify the effective mounted files. Magisk requires kernel OverlayFS. The module status in the manager reports the result of
startup checks.

When upgrading from `opcamera_derp17_allinone`, install the new ZIP once
from your root manager. Installation disables the old module and any
queued update of it. Reboot to activate `opcamera_8t_9r`. For rollback,
disable the new module before re-enabling the old one, then reboot.

The module supplies missing OEM APS libraries and patched camera components.
Unmodified camera libraries and CFR tuning files shared by LineageOS, crDroid
and the tested DerpFest donor are reused from the ROM; their original and
effective SHA-256 hashes are verified at install and boot. Required SPHAL
contexts are still applied. The ROM retains its postprocessing HIDL boundary,
graphics/DSP runtimes, system ABI libraries, kernel drivers and calibration.
A complete runtime regression on LineageOS is still pending.

## GitHub releases

**Build OPCamera** uploads a ZIP to Actions for pushes to `main`, pull
requests and manual builds. These CI ZIPs use a temporary test certificate.

To prepare an official release, open **Actions → Prepare OPCamera release →
Run workflow** on `main`. Choose `patch` (suggested), `minor`, `major`, or
`custom` with a value such as `1.1.0`. A bump increases `versionCode`
automatically. If you edit `version` and `versionCode` in
`module/module.prop` yourself, choose `current`.

The workflow builds with the release signing key from the `release`
environment, names the `Unreleased` changelog section after the new
version, and saves both to `main`. It creates a draft with the ZIP,
the full changelog and a short description for that version. Review the
draft and click **Publish release** as the latest release. Turn off **Create draft** to
build a signed Actions artifact without changing `main`.

Magisk, APatch and KernelSU check the `updateJson` URL in the installed
module. It points to [`module/update.json`](module/update.json) in this
repository. Publishing a release as latest regenerates this feed from
the tagged `module.prop` and the release assets.

[Changelog](module/CHANGELOG.md) · [OxygenOS build notes](docs/OXYGENOS-MIGRATION.md)
