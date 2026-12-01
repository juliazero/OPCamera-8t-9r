#!/system/bin/sh
# Validate original partition content, not a previous module's mounted overlay.
set -eu
LIST=$1
BB=$2
[ -s "$LIST" ] || exit 1
"$BB" mount --make-rprivate / || exit 1
BASE=$(mktemp -d /data/local/tmp/opcamera-rom.XXXXXX) || exit 1
cleanup() {
  umount "$BASE/odm" 2>/dev/null || :
  umount "$BASE/vendor" 2>/dev/null || :
  rmdir "$BASE/odm" "$BASE/vendor" "$BASE" 2>/dev/null || :
}
trap cleanup EXIT
mkdir "$BASE/vendor" "$BASE/odm"
for part in vendor odm; do
  /system/bin/mount -o bind "/$part" "$BASE/$part" || exit 1
  awk -v p="$BASE/$part" '$5==p {for(i=7;i<=NF;i++) if($i=="-" && ($(i+1)=="erofs" || $(i+1)=="ext4")) ok=1} END{exit !ok}' /proc/self/mountinfo || { echo "Cannot verify original $part partition"; exit 1; }
done
while read -r path expected; do
  [ -n "$path" ] || continue
  case "$path" in vendor/*|odm/*) ;; *) exit 1 ;; esac
  actual=$(sha256sum "$BASE/$path" 2>/dev/null | cut -d ' ' -f1)
  [ "$actual" = "$expected" ] || { echo "Missing or incompatible original ROM file: /$path (SHA-256: ${actual:-missing})"; exit 1; }
done < "$LIST"
echo "Original ROM dependencies verified"
# Generate optional media-profile overlays from the isolated original vendor view.
if [ "$#" -ge 3 ]; then
  sh "${0%/*}/stage-aac-profiles.sh" "$BASE/vendor" "$3/system/vendor"
fi
