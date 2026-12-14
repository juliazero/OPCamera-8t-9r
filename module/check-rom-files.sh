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
while IFS= read -r path; do
  [ -n "$path" ] || continue
  case "$path" in vendor/*|odm/*) ;; *) exit 1 ;; esac
  [ -s "$BASE/$path" ] || { echo "Missing or empty original ROM file: /$path"; exit 1; }
done < "$LIST"
echo "Original ROM dependencies found"
# Generate optional media-profile overlays from the isolated original vendor view.
if [ "$#" -ge 3 ]; then
  # Stage only ROM-provided APS dependencies. They must be labeled before
  # the root manager builds the mount tree inherited by Zygote.
  # Use this device's own files, never fixed hashes from another ROM.
  while IFS= read -r path; do
    [ -n "$path" ] || continue
    grep -Fxq "/$path" "$3/sphal-paths.txt" || continue
    dest="$3/system/$path"
    [ ! -e "$dest" ] || { echo "Unexpected bundled ROM dependency: $path"; exit 1; }
    mkdir -p "${dest%/*}"
    cp "$BASE/$path" "$dest"
  done < "$LIST"
  sh "${0%/*}/stage-aac-profiles.sh" "$BASE/vendor" "$3/system/vendor"
fi
