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
i=0
while [ "$(getprop sys.boot_completed)" != 1 ]; do
    [ "$i" -lt 90 ] || fail "Android boot completion timed out"
    sleep 2
    i=$((i+1))
done
# Audit after boot rather than repair global mounts after Zygote starts.
sh "$MODDIR/apply-labels.sh" >> "$LOG" 2>&1 || fail "Mounted APS dependency mismatch; see aps-compat.log"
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
    [ "$(sha256sum "$staged" 2>/dev/null | cut -d ' ' -f1)" = "$expected" ] || fail "Staged checksum mismatch: $path"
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
    actual="$(pm path --user 0 "$1" 2>/dev/null)"
    case "$actual" in
        "package:/product/priv-app/$2/$2.apk"|"package:/system/product/priv-app/$2/$2.apk") ;;
        *) fail "Package unavailable or shadowed: $1 ($actual)" ;;
    esac
    /system/bin/cmd package list packages -s --user 0 "$1" | grep -Fxq "package:$1" || fail "Not registered as system app: $1"
    check_file "$MODDIR/system/product/priv-app/$2/$2.apk" "${actual#package:}"
}
check_app com.oneplus.camera OnePlusCamera
check_app com.oneplus.camera.pictureprocessing OnePlusCameraPicProcService
check_app com.oneplus.camera.service OnePlusCameraService
if [ -f "$MODDIR/rom-camera-replacements.txt" ]; then
    while IFS= read -r dir; do
        case "$dir" in
            /system/product/*) dir="/product/${dir#/system/product/}" ;;
            /system/system_ext/*) dir="/system_ext/${dir#/system/system_ext/}" ;;
            /system/vendor/*) dir="/vendor/${dir#/system/vendor/}" ;;
        esac
        for old in "$dir"/*.apk; do
            [ -f "$old" ] || continue
            case "$old" in
                /product/priv-app/OnePlusCamera/OnePlusCamera.apk|/product/priv-app/OnePlusCameraService/OnePlusCameraService.apk|/product/priv-app/OnePlusCameraPicProcService/OnePlusCameraPicProcService.apk) continue ;;
            esac
            fail "ROM camera replacement failed: $old"
        done
    done < "$MODDIR/rom-camera-replacements.txt"
fi
[ "$(getprop persist.vendor.camera.EnableBeautyPreviewZero)" = 0 ] || fail "Preview level zero property not applied"
[ "$(getenforce)" = Enforcing ] || fail "SELinux is not Enforcing"
# Never dump the camera HAL during boot. A prematurely closed dumpsys pipe
# can deliver SIGPIPE to the legacy HIDL provider. Camera IDs and readiness
# are checked by the application before publishing its camera list.
i=0
while [ "$(service check media.camera 2>/dev/null)" != 'Service media.camera: found' ]; do
    [ "$i" -lt 15 ] || fail 'Camera service unavailable'
    sleep 2
    i=$((i+1))
done
# Require responsive registered services, not just a declared HAL or a PID.
# lshal list does not call IBase::debug or dump the legacy camera HAL.
i=0
while :; do
    hals="$(timeout 15 lshal list --types=b --neat -i -p -S 2>/dev/null)"
    provider="$(printf '%s\n' "$hals" | awk '$1 ~ /^android[.]hardware[.]camera[.]provider@[0-9.]+::ICameraProvider\// && $2 ~ /^[0-9]+$/ && $3=="alive" {print $2; exit}')"
    postproc="$(printf '%s\n' "$hals" | awk '$1=="vendor.qti.hardware.camera.postproc@1.0::IPostProcService/camerapostprocservice" && $2 ~ /^[0-9]+$/ && $3=="alive" {print $2; exit}')"
    [ -n "$provider" ] && [ -n "$postproc" ] && break
    [ "$i" -lt 5 ] || fail "Camera provider or postprocessing HIDL service not responsive"
    i=$((i+1))
    sleep 2
done
uid_state="$(timeout 10 cmd media.camera get-uid-state com.oneplus.camera --user 0 2>/dev/null)"
case "$uid_state" in active|idle) ;; *) fail "Camera service did not answer UID state query" ;; esac
log "PASS: CameraService responsive; HIDL provider PID=$provider, postproc PID=$postproc alive"

# Inspect the mount view inherited by 64-bit camera apps, and the actual
# provider view. Do not start applications or alter mount namespaces.
zygote="$(pidof zygote64)"
system_server="$(pidof system_server)"
case "$zygote" in ""|*[!0-9]*) fail "Cannot identify 64-bit Zygote" ;; esac
case "$system_server" in ""|*[!0-9]*) fail "Cannot identify system_server" ;; esac
check_view() {
    pid="$1"
    path="$2"
    cmp -s "$path" "/proc/$pid/root$path" || fail "Process $pid missing, unreadable or mismatched: $path"
}
check_sphal_view() {
    pid="$1"
    while IFS= read -r path; do
        [ -n "$path" ] || continue
        check_view "$pid" "$path"
        case "$(ls -Zd "/proc/$pid/root$path" 2>/dev/null)" in
            *u:object_r:same_process_hal_file:s0*) ;;
            *) fail "Process $pid SPHAL context mismatch or unreadable: $path" ;;
        esac
    done < "$MODDIR/sphal-paths.txt"
    if [ -f "$MODDIR/system/vendor/etc/camera/projectname" ]; then
        check_view "$pid" /vendor/etc/camera/projectname
        case "$(ls -Zd "/proc/$pid/root/vendor/etc/camera/projectname" 2>/dev/null)" in
            *u:object_r:same_process_hal_file:s0*) ;;
            *) fail "Process $pid camera project context mismatch" ;;
        esac
    fi
}
check_sphal_view "$zygote"
# Check actual vendor HAL, CHI, DSP, models and tuning dependencies.
for manifest in blob-allowed-hashes.txt rom-required-hashes.txt; do
    while read -r path expected accepted; do
        [ -n "$path" ] || continue
        case "$path" in vendor/*|odm/*) check_view "$provider" "/$path" ;; esac
    done < "$MODDIR/$manifest"
done
for name in media_profiles_vendor.xml media_profiles_kona.xml; do
    [ ! -f "$MODDIR/system/vendor/etc/$name" ] || check_view "$provider" "/vendor/etc/$name"
done
for name in OnePlusCamera OnePlusCameraService OnePlusCameraPicProcService; do
    for pid in "$zygote" "$system_server"; do
        check_view "$pid" "/product/priv-app/$name/$name.apk"
    done
done
check_view "$system_server" /system/etc/sysconfig/opcamera-hiddenapi.xml
# On an already running device, also inspect actual camera app processes.
# They are optional at boot; UID-dependent VFS visibility cannot be proven
# from Zygote alone and a root-side view cannot emulate an app's SELinux access.
for pkg in com.oneplus.camera com.oneplus.camera.service com.oneplus.camera.pictureprocessing; do
    for pid in $(pidof "$pkg"); do
        case "$pid" in *[!0-9]*) continue ;; esac
        [ -d "/proc/$pid" ] || continue
        check_sphal_view "$pid"
        log "PASS: running $pkg process $pid mount view"
    done
done
[ "$(pidof zygote64)" = "$zygote" ] || fail "Zygote restarted during checks"
[ -d "/proc/$provider" ] && [ -d "/proc/$postproc" ] || fail "Camera HAL restarted during checks"
log "PASS: boot readiness (mounts, package registration, live Binder/HIDL services, process views, SELinux); capture not exercised"
status '[✓] Working' || exit 1
