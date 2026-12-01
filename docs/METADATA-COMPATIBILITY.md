# Native camera metadata compatibility

The older OxygenOS app-local `libcamera_metadata.so` could not append new standard camera metadata tags from Android 17. Replacing it with the installed ROM library fixed the sampled errors, but removal of the app-local copy caused the camera to exit; private platform libraries are not necessarily available through the application linker namespace. No further bundled native libraries are removed.

## Reproducible app-local library

The build now replaces the existing arm64 library in both OnePlusCamera.apk and OnePlusCameraPicProcService.apk with a library compiled from pinned Apache-licensed AOSP Android 17 sources. The original OEM input SHA-256, source revisions and source SHA-256 values, NDK r29 compiler build and Windows tool hashes, and exact output hash are in `patches/oxygenos/metadata/metadata.json`. The adapter uses NDK logging APIs and retains AOSP metadata validation and security-event reporting. No ROM library is redistributed or overwritten. The module includes the AOSP license notice.

Windows builds automatically fetch only the required pinned NDK r29 compiler and arm64 headers/stubs; other hosts can supply official NDK r29 with `--ndk` (or `ANDROID_NDK_HOME`). The builder rejects unexpected source, tool or output hashes; the exact output was rebuilt independently on Windows. Offline builds require populated source/tool caches or the already hash-verified generated library. Non-Windows compilation was not tested.

## Physical device QA

OnePlus 8T, crDroid Android 17: the native smoke test loaded the source-built library and verified the name/type, insertion, append, validation, readback and vendor ID for all 19 previously rejected standard tags. Results matched the installed platform library. All required metadata imports of libCameraNext.so and libOnePlusCameraPicProcService.so were satisfied. The two test APKs were signed and installed. The camera started, initialized capture-decision processing, and loaded its own rebuilt library; sampled logs showed no unknown-tag or append errors. Full capture/recording regression and the integrated ZIP install are left to device testing.

## Thermal readings

The app keeps the OEM thermal helper when it returns a reading. Otherwise it discovers `skin-therm` (preferred) or `skin-therm-usr` by the reported thermal-zone type and reads millidegrees Celsius, without fixed zone indices. The real reading of 28.616 C was confirmed in the app on the 8T. No extra SELinux permission, root helper, synthetic temperatures, threshold modifications or HAL changes are introduced. A missing or invalid reading does not clear thermal protection flags. The battery uses ACTION_BATTERY_CHANGED; an absent flash sensor remains unavailable.
