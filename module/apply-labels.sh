#!/system/bin/sh
MODDIR=${0%/*}
LOG="$MODDIR/aps-compat.log"
CACHE="$MODDIR/.label-cache"
[ -f "$MODDIR/disable" ] && exit 0
[ -f "$MODDIR/skip_mount" ] && exit 0
mkdir -p "$CACHE" || exit 1
chmod 0700 "$CACHE"
: > "$LOG"
# Wait for the root manager overlay to become available.
i=0
while [ ! -f /vendor/lib64/libAlgoProcess.so ] && [ "$i" -lt 20 ]; do
  sleep 1
  i=$((i+1))
done
[ -f /vendor/lib64/libAlgoProcess.so ] || { echo "APS module is not mounted" >> "$LOG"; exit 1; }
{
  cat "$MODDIR/sphal-paths.txt"
  [ ! -f "$MODDIR/system/vendor/etc/camera/projectname" ] || printf '%s\n' /vendor/etc/camera/projectname
} | while IFS= read -r p; do
  [ -n "$p" ] || continue
  case "$p" in
    /vendor/lib64/*.so|/odm/lib64/*.so|\
    /vendor/lib64/camera/CFR_para2_OnePlus_EF017_UW_snapshot.bin|\
    /vendor/lib64/camera/CFR_OnePlus_UW_photo_preview.bin|\
    /vendor/lib64/camera/CFR_OnePlus_UW_video.bin|\
    /vendor/etc/camera/projectname) ;;
    *) continue ;;
  esac
  [ -f "$p" ] || { echo "MISSING $p" >> "$LOG"; continue; }
  staged="$MODDIR/system$p"
  if [ "$(cat "$MODDIR/root-manager" 2>/dev/null)" = magisk ]; then
    case "$p" in /odm/*) staged="$MODDIR/odm-files/${p#/odm/}" ;; esac
  fi
  if [ -f "$staged" ] && ! cmp -s "$p" "$staged"; then
    echo "MOUNT_MISMATCH $p" >> "$LOG"
    continue
  fi
  case "$(ls -Zd "$p")" in *same_process_hal_file*) continue;; esac
  f="$CACHE/${p#/}"
  mkdir -p "${f%/*}" || continue
  if ! cmp -s "$p" "$f"; then
    cp "$p" "$f.tmp" && chmod 0644 "$f.tmp" && mv -f "$f.tmp" "$f" || { echo "COPY_FAILED $p" >> "$LOG"; continue; }
  fi
  chcon u:object_r:same_process_hal_file:s0 "$f" && mount --bind "$f" "$p" && echo "LABEL_OK $p" >> "$LOG" || echo "LABEL_FAILED $p" >> "$LOG"
done