# Native camera metadata compatibility

## Device QA (OnePlus 8T, crDroid Android 17)

The stock APK bundles an older libcamera_metadata.so. The application-specific copy rejected newer standard tags when creating capture-decision metadata, while the platform also loaded its own library. An isolated test APK replaced only the bundled arm64 library with the current ROM /system/lib64/libcamera_metadata.so (SHA-256 7e7bfa597eff6c4c8f5717b5f33d922c7d1c2b56bf3e5f779f145dc1ce63710c). The native imports of libCameraNext.so were present and inspected metadata size/vendor-ID operations agreed. Four photos were saved; the sampled post-test logs contained no unknown-tag or append failures. Subsequent camera mode switching with the thermal patches also produced no such failures. These are limited tests, not an ABI compatibility proof or exhaustive image-quality validation.

The temperature-request and DeviceStateManager patches are integrated as checked smali diffs. The native substitution is **not included** in the reproducible release build: the test library is specific to the installed ROM. Do not copy it into other ROMs or replace the platform library globally. A release solution needs a reproducible compatible app-local library or a validated per-ROM mechanism, including picture-processing compatibility and full capture/recording regression testing. The stock native entry remains unchanged for now.

No synthetic temperature values are supplied and no system thermal thresholds or HAL protections are changed. A real skin temperature source accessible to the camera application remains unresolved.
