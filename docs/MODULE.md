# Module architecture

The module uses the root manager for systemless mounts. Magisk additionally
uses a read-only ODM overlay; Hybrid Mount handles ODM for APatch/KernelSU.

| File | Responsibility |
| --- | --- |
| `customize.sh` | Verify extracted ZIP, check ROM dependencies, prepare configuration and labels |
| `check-rom-files.sh` | Check original ROM dependencies and stage local APS dependencies before mounting |
| `check-camera-package.sh` | Resolve ROM camera package replacement paths |
| `post-fs-data.sh` | Set camera properties and prepare Magisk ODM overlay |
| `service.sh` | Start boot setup in the root manager mount namespace |
| `apply-labels.sh` | Restore required APS/SPHAL contexts using scoped bind mounts if necessary |
| `boot-status.sh` | Verify effective module mounts, package registration and camera service readiness |

## Manifests

- `payload-sha256.txt`: native payload paths and their current package SHA-256 values.
- `rom-required-files.txt`: ROM-provided dependency paths only; no fixed hashes.
- `sphal-paths.txt`: APS paths requiring the same-process HAL context, whether bundled or ROM-provided.
- `SHA256SUMS.txt`: generated checksum manifest for the entire extracted ZIP, verified before install-time changes.

APS dependencies listed in both ROM and SPHAL manifests are copied from the original installed ROM during installation, so their required SELinux contexts are inherited by Zygote with Magic Mount as well as OverlayFS. No reference ROM hashes or extra boot audits are used.

The optional AAC profile patch is applied only to a known preimage; unknown
profiles are left untouched. This is not a ROM compatibility requirement.
The boot status reports startup readiness, not a successful photo capture.
