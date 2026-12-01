# LineageOS SAT camera provider failure analysis

## Observed failure

A KB2003 running LineageOS 24.0-20261127-NIGHTLY-kebab (SDK 37) exhibited ten provider restarts in two logcat recordings dated 2026-12-01. The failures were five Video, three Photo and two Night sessions, all using logical camera ID 5. Video failed during preview/session initialization, before confirmed recording. The native HAL build IDs match those shipped by the module: camera.qcom.so `3934908def57365625a5b20a7b910a0a` and com.qti.chi.override.so `9dd6faa89bdd6f6a5309f27a02f85581`. Five failures ended in BPSNode::PostPipelineCreate()+1920 SIGSEGV; the other five ended in the provider's Flush self-kill.

For all ten failures, the sequence in the same provider PID is:

1. `CreateInitializePacket` / `CreateFlashResources` failure 6?27 ms before the pipeline error.
2. Sensor initialization failure, followed by `PrepareStreamOn`: sensor not configured.
3. `FinalizeDeferPipeline` failure for the second SAT pipeline (Preview, PreviewVideo or SuperNight).
4. `CreateOISSubmodule` failure at the pipeline error or 1?2 ms later, from another sensor worker.

The observed ordering does not establish a hardware fault, but it does not support treating the OIS warning as the primary cause. The flash initialization error is distinct from the optional missing flash-temperature sysfs path in the application. Do not mask HAL initialization failures or bypass flash/thermal protections.

## OIS and kernel comparison

The tester's tombstones and kernel log report `4.19.325-cip137-st21-perf-g9a15643e7397`. The working crDroid 17 device reports `4.19.325-cip136-st20-perf-g078365e5318d`. The reported revisions correspond to LineageOS `9a15643e7397578ccbc356a20e9cc25c02e114f6` and crDroid `078365e5318de0a30a41f9707070b610bcd20f13` in their respective android_kernel_oneplus_sm8250 repositories. Their Git subtree IDs match for `techpack/camera` (`c1c957004eaeba7d12b294efb601e687673b7d51`), `arch/arm64/boot/dts` and `arch/arm64/configs`. The reported version does not prove that the installed boot image is unmodified. Magisk boot-complete activity is present in the tester log.

Both devices enumerate matching physical sensor IDs. Both logs contain OIS `invalid opcode`, nonfatal CCI poll errors, and successful OIS firmware verification with identical verification sums. The captured kernel logs contain 43 and 14 invalid-opcode entries and 17 and 5 successful OIS firmware verifications respectively; the capture durations and workloads differ. No firmware verification failure is visible. In the inspected common OIS source, the default command handler logs `invalid opcode` and exits with the initial return value zero; the actual opcode is not printed. The source line number differs from the runtime diagnostic, so the exact compiled implementation and command cannot be established from these logs alone. There is no demonstrated OIS malfunction on the working phone. The firmware verification does not by itself prove optical stabilization performance.

## Disposition

Keep the current HAL and OIS behavior unchanged. The reported failure is in the HAL/SAT sensor initialization path, not demonstrated to be a Java API regression or an installation failure. The common kernel sources match, but effective firmware, loaded auxiliary vendor components, other root modules, runtime state and hardware remain unverified on the affected device. The reports predate the integrated AOSP metadata/thermal update (`c246a5f`); that update is not a proven fix for the SAT failure.

Next discriminating tests on the affected device: stock LineageOS camera and torch with the OPCamera module disabled after reboot; then the latest integrated module with unrelated root modules disabled. Obtain the exact firmware/ROM build and effective vendor dependency hashes if the failure persists. Avoid changing the working implementation or claiming a general LineageOS incompatibility without a controlled reproduction.
