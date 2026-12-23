#!/usr/bin/env bash

set -euo pipefail

APP_ID="org.kde.krita"
KEY_SERVICE="comfyui"
KEY_APPLICATION="krita"
KEY_NAME="api"

SCRIPT_DIR="$(cd -- "${BASH_SOURCE[0]%/*}" && pwd)"
BASE_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
LAUNCHER="$SCRIPT_DIR/start_krita_comfy.sh"
DESKTOP_DIR="$BASE_DIR/Config/Applications/Krita"
DESKTOP_FILE="$DESKTOP_DIR/$APP_ID.desktop"
APPLICATIONS_DIR="$HOME/.local/share/applications"
DESKTOP_LINK="$APPLICATIONS_DIR/$APP_ID.desktop"

fail() {
    printf 'ERROR: %s\n' "$1" >&2
    exit 1
}

for dependency in secret-tool flatpak; do
    command -v "$dependency" >/dev/null 2>&1 ||
        fail "$dependency is not installed."
done

[[ -f "$LAUNCHER" ]] || fail "Krita launcher not found: $LAUNCHER"

printf '\nEnter your Krita ComfyUI API key: '
read -r -s API_KEY
printf '\n'

if [[ -z "$API_KEY" ]]; then
    fail "API key cannot be empty."
fi

if ! printf '%s' "$API_KEY" | secret-tool store \
    --label="Krita ComfyUI API Key" \
    service "$KEY_SERVICE" \
    application "$KEY_APPLICATION" \
    key "$KEY_NAME"; then
    unset API_KEY
    fail "Could not store the API key in GNOME Keyring."
fi

unset API_KEY
chmod 700 "$LAUNCHER"
printf 'API key stored in GNOME Keyring.\nLauncher configured: %s\n' "$LAUNCHER"

SOURCE_DESKTOP=""
for candidate in \
    "$HOME/.local/share/flatpak/exports/share/applications/$APP_ID.desktop" \
    "/var/lib/flatpak/exports/share/applications/$APP_ID.desktop"; do
    if [[ -f "$candidate" ]]; then
        SOURCE_DESKTOP="$candidate"
        break
    fi
done

if [[ -z "$SOURCE_DESKTOP" ]]; then
    fail "Could not find Krita's original desktop file."
fi

mkdir -p "$DESKTOP_DIR" "$APPLICATIONS_DIR"
cp -- "$SOURCE_DESKTOP" "$DESKTOP_FILE"
printf 'Desktop file copied from: %s\n' "$SOURCE_DESKTOP"

if ! grep -q '^Exec=' "$DESKTOP_FILE"; then
    fail "No Exec= line found in desktop file."
fi

sed -i "0,/^Exec=/{s|^Exec=.*|Exec=$LAUNCHER %U|}" "$DESKTOP_FILE"
ln -sfn -- "$DESKTOP_FILE" "$DESKTOP_LINK"
printf 'Desktop entry configured: %s\n' "$DESKTOP_LINK"

flatpak override --user --unset-env=KRITA_COMFYUI_API_KEY "$APP_ID"

printf '\nKrita ComfyUI configuration completed.\n'
printf 'Launch Krita from the applications menu.\n'
