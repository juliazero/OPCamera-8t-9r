# Legacy CHI CPU-set compatibility

On the tested OnePlus 8T (KB2003, Android SDK 37), the legacy CHI provider
attempted to write to the system-wide foreground/background CPU sets.
Those files are owned by root, and the camera HAL runs as cameraserver.
The background worker retried roughly every 20 seconds, even while the
camera was closed.

The separate, hash-bound `lib64_hw_com.qti.chi.override.cpuset.json` layer
targets the exact previously verified CHI binary. It skips global CPU-set
writes and leaves CPU-set scheduling to Android. The background worker
retains its semaphore waits; the synchronous background path retains its
mutex cleanup. No additional SELinux permission or global chmod is used.

Tested on 2026-12-06 using the local APatch/Hybrid Mount installation:
the provider booted, the module reported Working, photo and portrait JPEGs
and an ordinary video were saved, and two camera reopen operations returned
to STARTED. The provider PID remained stable. No recurring CPU-set write
error or camera crash was observed over approximately seven minutes.

Remaining observations: the PictureProcessingService's optional
mwStereoParams.bin probe receives EACCES; root stat confirmed that file is
absent on this device. The native processing path also reads vendor
properties that are not exposed to privileged apps. Neither observation
justifies granting broad access to vendor persist or vendor_default_prop.
The preview-node FaceBeauty metadata and AWB color-sensor errors require
separate investigation. The original Activity destroy timeout was not
reproduced during these reopen tests. Aperture is disabled on this device;
cross-app handoff was not tested. No image-quality equivalence or 9R
hardware validation is claimed.
