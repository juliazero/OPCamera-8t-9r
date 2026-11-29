#!/system/bin/sh
[ "$BOOTMODE" = true ] || abort "! Install from the root manager app, not recovery."
[ "$(getprop ro.board.platform)" = kona ] || abort "! SM8250/SM8250-AC only."
[ "$(getprop ro.build.version.sdk)" = 37 ] || abort "! Android 17 (SDK 37) only."
DEVICES="$(getprop ro.product.device) $(getprop ro.product.vendor.device) $(getprop ro.product.system.device) $(getprop ro.product.odm.device) $(getprop ro.build.product)"
MODEL="$(getprop ro.product.model)"
case "$MODEL" in LE2100|LE2101) device=lemonades ;; KB2000|KB2001|KB2003|KB2005|KB2007) device=kebab ;; *) case " $DEVICES " in
  *" lemonades "*|*" OnePlus9R "*) device=lemonades ;;
  *" kebab "*|*" OnePlus8T "*) device=kebab ;;
  *) case "$MODEL" in KB2000|KB2001|KB2003|KB2005|KB2007) device=kebab ;; LE2100|LE2101) device=lemonades ;; *) abort "! OnePlus 8T (kebab) / 9R (lemonades) only." ;; esac ;;
esac ;; esac
if [ "$APATCH" = true ]; then
  manager=apatch
  [ "$HYBRID_MOUNT" = true ] || [ -f /data/adb/metamodule/metamount.sh ] || abort "! Install and enable an ODM-capable mounting metamodule first."
elif [ "$KSU" = true ]; then
  manager=kernelsu
  [ -f /data/adb/metamodule/metamount.sh ] || abort "! Install and enable an ODM-capable mounting metamodule first."
elif [ -n "$MAGISK_VER_CODE" ]; then
  manager=magisk
else
  abort "! Unsupported root manager."
fi
version="$(sed -n 's/^version=//p' "$MODPATH/module.prop")"
ui_print "- OPCamera $version / $device / $manager"
[ "$device" != lemonades ] || ui_print "! OnePlus 9R: compatibility checks only; hardware testing pending."
[ "$manager" != kernelsu ] || ui_print "! KernelSU has not been tested on hardware."
# Exact staged hash, then known stock/previous patch hashes. Required HAL files must exist.
while read -r path expected accepted; do
  [ -n "$path" ] || continue
  staged="$MODPATH/system/$path"
  [ -f "$staged" ] || abort "! Missing staged file: $path"
  [ "$(sha256sum "$staged" | cut -d ' ' -f1)" = "$expected" ] || abort "! Staged checksum mismatch: $path"
  if [ -e "/$path" ] || [ -L "/$path" ]; then
    actual="$(sha256sum "/$path" 2>/dev/null | cut -d ' ' -f1)"
    case " $expected $accepted " in *" $actual "*) [ -n "$actual" ] || abort "! Cannot read /$path" ;; *) abort "! Incompatible existing file: /$path" ;; esac
  else
    case "$path" in vendor/lib64/hw/*|vendor/lib64/camera/components/*|vendor/lib/rfsa/adsp/libhta_dsp_skel.so) abort "! Required HAL is missing: /$path" ;; esac
  fi
done < "$MODPATH/blob-allowed-hashes.txt"
# The front OEM preview graph loads these vendor-supplied libraries.
for path in /vendor/lib64/camera/components/com.oneplus.node.preview.so /vendor/lib64/libarcsoft_beautyshot_4.0.so; do
  [ -f "$path" ] || abort "! Required OEM preview library is missing: $path"
done

# All declared APS/SPHAL libraries must be present in the payload or target ROM.
while IFS= read -r path; do
  [ -n "$path" ] || continue
  [ -f "$MODPATH/system$path" ] || [ -f "$path" ] || abort "! Required APS library missing: $path"
done < "$MODPATH/sphal-paths.txt"

# Refuse conflicting split-module installations.
for old in opcamera_derp17_kebab opcamera_derp17_blobs opcamera_derp17_aps_compat opcamera_derp17_hw_jpeg; do
  for d in "/data/adb/modules/$old" "/data/adb/modules_update/$old"; do
    [ ! -d "$d" ] || [ -f "$d/disable" ] || [ -f "$d/remove" ] || abort "! Disable legacy module $old and reboot before installing."
  done
done
set_perm_recursive "$MODPATH" 0 0 0755 0644
# Label only known paths, never overwrite directory-specific contexts recursively.
# Android plat_file_contexts: /vendor/lib64/hw is vendor_hal_file,
# /vendor/etc and descendants are vendor_configs_file. HAL .so files are vendor_file.
for path in vendor odm vendor/lib vendor/lib/rfsa vendor/lib/rfsa/adsp vendor/lib64 odm/lib64 vendor/lib64/camera vendor/lib64/camera/components odm/lib64/hta_lib; do
  [ ! -d "$MODPATH/system/$path" ] || set_perm "$MODPATH/system/$path" 0 0 0755 u:object_r:vendor_file:s0
done
set_perm "$MODPATH/system/vendor/lib64/hw" 0 0 0755 u:object_r:vendor_hal_file:s0
for path in vendor/etc vendor/etc/camera; do
  set_perm "$MODPATH/system/$path" 0 0 0755 u:object_r:vendor_configs_file:s0
done
while read -r path expected accepted; do
  [ -n "$path" ] || continue
  case "$path" in
    vendor/etc/*|odm/etc/*) context=vendor_configs_file ;;
    vendor/lib64/*|odm/lib64/*|vendor/lib/rfsa/adsp/libhta_dsp_skel.so) context=vendor_file ;;
    *) abort "! Unexpected native payload path: $path" ;;
  esac
  set_perm "$MODPATH/system/$path" 0 0 0644 "u:object_r:$context:s0"
done < "$MODPATH/blob-allowed-hashes.txt"
case "$(ls -Zd "$MODPATH/system/vendor/lib64/hw")" in *u:object_r:vendor_hal_file:s0*) ;; *) abort "! HAL directory context mismatch" ;; esac
case "$(ls -Zd "$MODPATH/system/vendor/etc/camera")" in *u:object_r:vendor_configs_file:s0*) ;; *) abort "! Camera config directory context mismatch" ;; esac
while IFS= read -r path; do
  [ -n "$path" ] || continue
  [ ! -f "$MODPATH/system$path" ] || set_perm "$MODPATH/system$path" 0 0 0644 u:object_r:same_process_hal_file:s0
done < "$MODPATH/sphal-paths.txt"
for path in vendor/lib64/hw/camera.qcom.so vendor/lib64/hw/com.qti.chi.override.so vendor/lib64/camera/components/com.oneplus.node.preview_nv.so vendor/lib64/camera/components/com.oneplus.node.preview.so; do
  case "$(ls -Z "$MODPATH/system/$path")" in *u:object_r:vendor_file:s0*) ;; *) abort "! HAL context mismatch: $path" ;; esac
done
# Classic Magisk does not consistently mount a standalone /odm.
# Use a read-only ODM-only overlay at boot, never remount a physical partition rw.
if [ "$manager" = magisk ]; then
  [ -d /odm/lib64 ] || abort "! Missing /odm/lib64."
  grep -qw overlay /proc/filesystems || abort "! Magisk ODM fallback requires kernel OverlayFS."
  mv "$MODPATH/system/odm" "$MODPATH/odm-files" || abort "! Cannot stage ODM files."
fi
printf '%s\n' "$manager" > "$MODPATH/root-manager"
set_perm "$MODPATH/root-manager" 0 0 0644
for script in post-fs-data.sh service.sh apply-labels.sh boot-status.sh; do
  set_perm "$MODPATH/$script" 0 0 0755
done
# Invalidate only the parsed camera package cache.
if [ -d /data/system/package_cache ]; then
  find /data/system/package_cache -type f -name 'OnePlusCamera-16-*' -delete 2>/dev/null
fi
# Run after validation and staging so a rejected package leaves the old module enabled.
sh "$MODPATH/migrate-module-id.sh" /data/adb || abort "! Could not disable the previous OPCamera module."
ui_print "- Installation complete. Reboot."
