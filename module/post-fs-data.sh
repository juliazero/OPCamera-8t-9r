#!/system/bin/sh
MODDIR=${0%/*}
LOG="$MODDIR/props.log"
[ -f "$MODDIR/disable" ] && exit 0
[ -f "$MODDIR/skip_mount" ] && exit 0
# Magisk-only read-only ODM overlay. No upperdir or changes to the physical partition.
if [ "$(cat "$MODDIR/root-manager" 2>/dev/null)" = magisk ]; then
  # Magisk can skip module sepolicy.rule when no preinit storage is available.
  # Reapply only this module's existing camera HAL rules before apps start.
  POLICY=/data/adb/magisk/magiskpolicy
  if [ -x "$POLICY" ] && [ -f "$MODDIR/sepolicy.rule" ]; then
    if "$POLICY" --live --apply "$MODDIR/sepolicy.rule" > "$MODDIR/sepolicy.log" 2>&1; then
      echo "Camera HAL policy applied" >> "$MODDIR/sepolicy.log"
    else
      echo "Camera HAL policy application failed" >> "$MODDIR/sepolicy.log"
      exit 1
    fi
  else
    echo "Missing magiskpolicy or sepolicy.rule" > "$MODDIR/sepolicy.log"
    exit 1
  fi
  ODM="$MODDIR/odm-files/lib64"
  if [ -d "$ODM" ]; then
    # restorecon may have run after installation.
    find "$ODM" -type d -exec chcon u:object_r:vendor_file:s0 {} \;
    find "$ODM" -type f -exec chcon u:object_r:vendor_file:s0 {} \;
    # Restore contexts on staged ODM APS files before mounting.
    while IFS= read -r path; do
      case "$path" in
        /odm/lib64/*)
          f="$MODDIR/odm-files/${path#/odm/}"
          [ ! -f "$f" ] || chcon u:object_r:same_process_hal_file:s0 "$f" || exit 1
          ;;
      esac
    done < "$MODDIR/sphal-paths.txt"
    if mount -t overlay -o "ro,lowerdir=$ODM:/odm/lib64" OPCamera /odm/lib64; then
      echo "ODM overlay mounted" > "$MODDIR/odm.log"
    else
      echo "ODM overlay failed; disable OPCamera and reboot" > "$MODDIR/odm.log"
      exit 1
    fi
  fi
fi
if command -v resetprop >/dev/null 2>&1; then
  rp() { resetprop "$@"; }
elif [ -x /data/adb/apd ]; then
  rp() { /data/adb/apd resetprop "$@"; }
else
  echo "resetprop unavailable; camera package properties not applied" > "$LOG"
  exit 0
fi
: > "$LOG"
add_package() {
  prop="$1"
  default="$2"
  existing="$(getprop "$prop")"
  [ -n "$existing" ] || existing="$default"
  case ",$existing," in
    *,com.oneplus.camera,*) value="$existing" ;;
    *) value="${existing:+$existing,}com.oneplus.camera" ;;
  esac
  if rp -n "$prop" "$value"; then
    echo "$prop=$value" >> "$LOG"
  else
    echo "FAILED: $prop" >> "$LOG"
  fi
}
add_package vendor.camera.aux.packagelist android
add_package persist.camera.privapp.list ""
add_package persist.vendor.camera.privapp.list ""
