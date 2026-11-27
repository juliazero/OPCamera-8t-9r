# OPCamera for OnePlus 8T / 9R

Patch-only build project for OxygenOS Camera 5.9.84 on Android 17 custom ROMs.
No proprietary APKs, firmware, native libraries or OEM JARs are distributed
in this repository. Build the module locally from the original donor ROM.

- OnePlus 8T (kebab): hardware-tested on Android 17 / crDroid with APatch.
- OnePlus 9R (lemonades): supported by the installer, subject to strict
  native library compatibility checks; physical-device testing is pending.
- Magisk / KernelSU installation paths are included but not hardware-tested.
- SELinux remains Enforcing. No replacement of ROM-owned cameraserver or
  Android framework.

See [CHANGELOG.md](CHANGELOG.md) for all changes retained in 1.0.2.

## Quick start

Requirements: Python 3.12 or newer, Internet access and at least 15 GB of
free disk space for the ROM, extracted partitions, build tools and temporary
files. No administrator privileges are required for the native builder.

Windows (PowerShell):

```powershell
py -3.12 build.py
```

Linux / macOS:

```sh
python3 build.py
```

The builder downloads and checks the tools locally, fetches the donor ROM,
extracts the required files, validates the exact inputs, applies the patches,
assembles the DEX files, aligns and signs all three APKs, and builds the module.

Output: `dist/OPCamera-v1.0.2-8T-9R.zip`.

**Tool installation is local to the checkout.** Java/keytool are reused if
available; otherwise a Temurin JDK is downloaded from Adoptium with its
published checksum. JADX 1.5.7, Android SDK Build Tools 36.0.0, and the EROFS
tools (1.9.4) are downloaded from the original tool distributors with pinned
archive checksums. No package manager, root permissions or system-wide
changes are required. On Apple Silicon or Linux ARM64, if Google's SDK
zipalign binary is not runnable on your host, use the Docker alternative.

## Donor ROM

Only **one** original ROM is needed: DerpFest 17 for OnePlus 8T/9R dated
2026-11-13. Obtain it from the original donor distribution:

[November 13 donor ROM (Google Drive)](https://drive.google.com/file/d/1W8MQF4DxO-A7S3Z4qg-drmQe9n5tkD3P/view)

The October donor is not required: the three APKs, support JAR, permission
XMLs and DSP library previously sourced from October are byte-identical in
the November build. The native vendor and ODM files are also sourced from
November.

The full OTA payload manifest SHA-256 is
`32c6ccfc9b167e8fba7504497c7ce6840c94f2583dcb2b190f72e2a30fc94041`
The manifest, all reconstructed partition
images and every required source file are checked against `sources.json`.
Other donor revisions are rejected; do not change these hashes simply to
make an incompatible ROM pass validation.

If Google Drive presents a quota or confirmation page, download the exact
ROM in your browser and run:

```sh
python build.py --rom /path/to/DerpFest-November.zip
```

On Windows use `py -3.12` and quote the ROM path. No second donor is needed.
The download, payload and extracted files are cached in ignored directories.
Host-specific SDK, EROFS and JDK caches are separate, so native and Docker
builds can share the same checkout.

### Advanced: local sources and tools

If you already extracted the original ROM partitions, place files in
`inputs/` using the exact paths in `sources.json` (e.g.
`inputs/product/priv-app/OnePlusCamera/OnePlusCamera.apk`). Alternatively
provide a directory containing verified `product.img`, `system.img`,
`vendor.img` and `odm.img` with `--images`.

```sh
python build.py --extract-only
python build.py --offline
python build.py --offline --inputs /path/to/extracted --output dist/local.zip
```

The offline command requires complete local inputs and cached or explicitly
supplied tools. `--jdk`, `--jadx`, `--sdk`, and `--erofs` can override
the tool locations. `--help` lists all options.

## Docker alternative

Use this route if native prerequisites are unavailable, especially on
non-x86 Linux or macOS hosts. Install and start Docker Desktop (Windows/macOS)
or Docker Engine (Linux), then run from the repository directory.

```sh
docker build --platform linux/amd64 -t opcamera-builder .
docker run --rm --platform linux/amd64 -v "$(pwd):/work" opcamera-builder
```

PowerShell:

```powershell
docker build --platform linux/amd64 -t opcamera-builder .
docker run --rm --platform linux/amd64 -v "${PWD}:/work" opcamera-builder
```

Keep downloaded tools and inputs on the mounted checkout. On Linux, add
`--user "$(id -u):$(id -g)"` to avoid root-owned output files. No device,
privileged container, or host filesystem outside the checkout is needed.

## Signing and installation

A new private local key is generated in `.keys/` on the first build.
Keep the same key and password for subsequent builds. They are never
included in Git or the module ZIP. Since each builder has its own signing
certificate, a generated ZIP is not byte-identical to another person's
signed archive, even though its APK payloads and native files are identical.

Do not install over an existing OnePlus Camera APK signed with a different
certificate. Check the existing installation first and back up your data;
the builder does not uninstall apps or erase app data automatically.

Install the generated ZIP through APatch, KernelSU or Magisk Manager, then
reboot. APatch and KernelSU need an active ODM-capable mounting metamodule.
Magisk needs kernel OverlayFS for its read-only ODM fallback. Do not combine
multiple competing camera modules. Read [module/README.txt](module/README.txt).

## Repository layout

- `patches/smali/`: standard unified diffs grouped by APK, DEX and
  feature/class; per-DEX metadata records exact input and output hashes.
- `patches/native/`: binary byte edits with exact preimage/output hashes.
- `patches/manifests/`: binary AndroidManifest.xml edits.
  No complete DEX files or native libraries are included.
- `sources.json`: exact source paths, SHA-256 hashes, patches and APK entry
  hashes.
- `module/`: text-only module scripts, metadata, permission configuration
  and documentation. No proprietary payloads.
- `build.py`: source verification, patch application, local signing and ZIP
  assembly.
- `scripts/`: tool bootstrap, full OTA payload and filesystem extraction,
  repository checks and tests.
- `docs/VALIDATION.md`: tested build paths and known limitations.

Run `python -m unittest discover -s tests -v` for source-only tests. The CI
workflow validates the text-only repository on Windows, Linux and macOS;
it does not fetch or publish proprietary binaries.

## Attribution and redistribution

Original camera software and native libraries belong to their respective
OnePlus/Qualcomm copyright holders. Donor integration credits go to the
DerpFest contributors. Port and patch integration: juliazero.

This repository contains build scripts and patches only. Obtain the donor
ROM from its original distributor and comply with the applicable terms.
Do not commit inputs, downloaded tools, generated ZIPs, APKs, private keys
or extracted blobs. Redistribution rights for proprietary binaries have
not been verified. See NOTICE.md; no license to the proprietary software
is granted here.

## Verify against a reference release

If you have the original stable module ZIP locally, compare it with your
locally signed build without distributing either archive:

```sh
python scripts/compare_release.py /path/to/reference.zip dist/OPCamera-v1.0.2-8T-9R.zip
```

Use the actual output filename (normally `dist/OPCamera-v1.0.2-8T-9R.zip`).
The comparison verifies both checksum manifests, all non-APK payloads, and
all entries within the three APKs. Signing blocks and ZIP metadata are not
compared; the builder verifies APK signatures separately.

The full native payload and original OEM compatibility JAR are deliberately
retained in 1.0.2. The JAR is installed under the separate name
`opcamera-fwk.jar`, not over the ROM's bootclasspath `oplus-fwk.jar`.
The module retains its own compatible HTA skeleton and private DSP assets
for PictureProcessing: an identical copy in a different ROM location is not
necessarily readable by the app or discoverable by FastRPC. This keeps the
stable payload independent of optional duplicate libraries in a target ROM.

## Patch format

Smali changes are ordinary unified diffs, reviewable on GitHub and compatible
with `git apply` from the disassembled DEX directory. The builder uses a
strict Python unified-diff reader, so Git and external patch utilities are
not required to build. Each class and the complete DEX are verified before
and after patching; fuzzy matching is intentionally disabled.

Feature patches are named by purpose. Classes containing interdependent
changes remain grouped rather than introducing order-sensitive edits.
The `dex-field-normalization/` directory contains field-declaration
differences needed to reproduce the reference DEX byte-for-byte; these
are distinct from the private DSP asset fix.

Native ELF and compiled manifest patches retain JSON offsets, replacement
bytes and exact file hashes. See the per-DEX `metadata.json` files and
`sources.json` for the application order and checksum references.
