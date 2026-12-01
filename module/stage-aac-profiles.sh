#!/system/bin/sh
# Stage the AAC cap from the actual original ROM, not a bundled profile.
# Only the tested kona profile is accepted; unknown ROMs keep their own configuration.
set -eu
SRC=$1
DEST=$2
for name in media_profiles_vendor.xml media_profiles_kona.xml; do
    file="$SRC/etc/$name"
    [ -f "$file" ] || continue
    hash=$(sha256sum "$file" | cut -d ' ' -f1)
    case "$hash" in
        20c3338fd3faf91bd6d5502ac16bc465330c9759c46ffd7ee69aa4c128cb8b8c) ;;
        *) echo "AAC: leaving unverified ROM profile $name unchanged"; continue ;;
    esac
    mkdir -p "$DEST/etc"
    # The verified preimage has exactly one matching AAC encoder cap.
    # Other codec caps and per-camera recording profiles are untouched.
    sed '/<AudioEncoderCap name="aac" enabled="true"/,/\/>/s/maxBitRate="96000"/maxBitRate="192000"/' "$file" > "$DEST/etc/$name.tmp"
    if [ "$(sha256sum "$DEST/etc/$name.tmp" | cut -d ' ' -f1)" != c4d23ca2eed8f5ae00aad86a8df8f5305387dfec3cb05bff9bd5d11702db1560 ]; then
        rm -f "$DEST/etc/$name.tmp"
        echo "AAC: unexpected patched profile $name" >&2
        exit 1
    fi
    mv "$DEST/etc/$name.tmp" "$DEST/etc/$name"
    echo "AAC: staged 192 kb/s cap for $name"
done
