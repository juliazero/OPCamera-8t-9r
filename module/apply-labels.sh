#!/system/bin/sh
MODDIR=${0%/*}
LOG="$MODDIR/aps-compat.log"
[ -f "$MODDIR/disable" ] && exit 0
[ -f "$MODDIR/skip_mount" ] && exit 0
: > "$LOG" || exit 1
manager="$(cat "$MODDIR/root-manager" 2>/dev/null)"
result=0
while IFS= read -r path; do
    [ -n "$path" ] || continue
    staged="$MODDIR/system$path"
    if [ "$manager" = magisk ]; then
        case "$path" in /odm/*) staged="$MODDIR/odm-files/${path#/odm/}" ;; esac
    fi
    if [ ! -f "$staged" ] || [ ! -f "$path" ]; then
        echo "MISSING $path" >> "$LOG"
        result=1
        continue
    fi
    if ! cmp -s "$staged" "$path"; then
        echo "MOUNT_MISMATCH $path" >> "$LOG"
        result=1
        continue
    fi
    case "$(ls -Zd "$path")" in
        *u:object_r:same_process_hal_file:s0*) echo "LABEL_OK $path" >> "$LOG" ;;
        *) echo "LABEL_FAILED $path" >> "$LOG"; result=1 ;;
    esac
done < "$MODDIR/sphal-paths.txt"
exit "$result"
