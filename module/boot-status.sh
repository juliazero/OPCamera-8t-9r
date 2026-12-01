#!/system/bin/sh
MODDIR=${0%/*}
LOG="$MODDIR/status.log"
[ -f "$MODDIR/disable" ] && exit 0
[ -f "$MODDIR/skip_mount" ] && exit 0
umask 022
: > "$LOG" || exit 1
log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG"; }
status() {
    tmp="$MODDIR/.module.prop.status.$$"
    grep -q '^description=' "$MODDIR/module.prop" || return 1
    sed "s|^description=.*|description=$1|" "$MODDIR/module.prop" > "$tmp" &&
        chmod 0644 "$tmp" && mv -f "$tmp" "$MODDIR/module.prop" || { rm -f "$tmp"; return 1; }
}
fail() {
    log "FAIL: $*"
    status '[✗] Not working. Check status.log.'
    exit 1
}
status '[?] Checking...' || exit 1
log "Starting boot checks"
sh "$MODDIR/apply-labels.sh" >> "$LOG" 2>&1 || fail "Library label setup failed; see aps-compat.log"
if grep -Eq '^(MISSING|MOUNT_MISMATCH|COPY_FAILED|LABEL_FAILED) ' "$MODDIR/aps-compat.log" 2>/dev/null; then
    fail "Library label setup reported errors; see aps-compat.log"
fi
i=0
while [ "$(getprop sys.boot_completed)" != 1 ]; do
    [ "$i" -lt 90 ] || fail "Android boot completion timed out"
    sleep 2
    i=$((i+1))
done
manager="$(cat "$MODDIR/root-manager" 2>/dev/null)"
check_file() {
    [ -f "$1" ] && [ -f "$2" ] && cmp -s "$1" "$2" || fail "Missing or mismatched file: $2"
}
[ -s "$MODDIR/blob-allowed-hashes.txt" ] || fail "Native file list missing"
while read -r path expected accepted; do
    [ -n "$path" ] || continue
    staged="$MODDIR/system/$path"
    if [ "$manager" = magisk ]; then
        case "$path" in odm/*) staged="$MODDIR/odm-files/${path#odm/}" ;; esac
    fi
    check_file "$staged" "/$path"
done < "$MODDIR/blob-allowed-hashes.txt"
[ -s "$MODDIR/rom-required-hashes.txt" ] || fail "ROM dependency list missing"
while read -r path expected; do
    [ -n "$path" ] || continue
    actual=$(sha256sum "/$path" 2>/dev/null | cut -d ' ' -f1)
    [ "$actual" = "$expected" ] || fail "Missing or incompatible effective ROM dependency: /$path"
done < "$MODDIR/rom-required-hashes.txt"
if [ -f "$MODDIR/system/vendor/etc/camera/projectname" ]; then
    check_file "$MODDIR/system/vendor/etc/camera/projectname" /vendor/etc/camera/projectname
fi
for name in media_profiles_vendor.xml media_profiles_kona.xml; do
    [ ! -f "$MODDIR/system/vendor/etc/$name" ] || check_file "$MODDIR/system/vendor/etc/$name" "/vendor/etc/$name"
done
for path in etc/sysconfig/opcamera-hiddenapi.xml; do
    check_file "$MODDIR/system/$path" "/system/$path"
done
check_app() {
    check_file "$MODDIR/system/product/priv-app/$2/$2.apk" "/product/priv-app/$2/$2.apk"
    actual="$(pm path --user 0 "$1" 2>/dev/null | sed -n 's/^package://p' | head -n 1)"
    [ -n "$actual" ] || fail "Package unavailable: $1"
    check_file "$MODDIR/system/product/priv-app/$2/$2.apk" "$actual"
}
check_app com.oneplus.camera OnePlusCamera
check_app com.oneplus.camera.pictureprocessing OnePlusCameraPicProcService
check_app com.oneplus.camera.service OnePlusCameraService
[ "$(getprop persist.vendor.camera.EnableBeautyPreviewZero)" = 0 ] || fail "Preview level zero property not applied"
[ "$(getenforce)" = Enforcing ] || fail "SELinux is not Enforcing"
i=0
while :; do
    count="$(dumpsys -t 5 media.camera 2>/dev/null | awk '/Number of camera devices:/{print $NF; exit}')"
    case "$count" in ''|*[!0-9]*) count=0 ;; esac
    [ "$count" -ge 8 ] && break
    [ "$i" -lt 15 ] || fail "Expected at least 8 camera devices; found $count"
    sleep 2
    i=$((i+1))
done
log "PASS: native files, OEM support files, effective APKs, SELinux, camera devices=$count"
status '[✓] Working' || exit 1

