#!/usr/bin/env bash

set -euo pipefail

fail() {
    local message="$1"
    printf 'ERROR: %s\n' "$message" >&2
    if command -v notify-send >/dev/null 2>&1; then
        notify-send "Krita ComfyUI" "$message"
    fi
    exit 1
}

command -v secret-tool >/dev/null 2>&1 ||
    fail "secret-tool is not installed. Install the libsecret package."
command -v flatpak >/dev/null 2>&1 ||
    fail "Flatpak is not installed."

if ! KRITA_COMFYUI_API_KEY="$(
    secret-tool lookup service comfyui application krita key api
)"; then
    fail "Unable to retrieve the Krita ComfyUI API key from GNOME Keyring."
fi

if [[ -z "$KRITA_COMFYUI_API_KEY" ]]; then
    fail "Krita ComfyUI API key not found in GNOME Keyring."
fi

export KRITA_COMFYUI_API_KEY
exec flatpak run org.kde.krita "$@"
