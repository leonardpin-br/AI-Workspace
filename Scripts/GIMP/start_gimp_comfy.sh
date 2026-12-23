#!/usr/bin/env bash

set -euo pipefail

fail() {
    local message="$1"
    printf 'ERROR: %s\n' "$message" >&2
    if command -v notify-send >/dev/null 2>&1; then
        notify-send "GIMP Comfy Cloud" "$message"
    fi
    exit 1
}

command -v secret-tool >/dev/null 2>&1 ||
    fail "secret-tool is not installed. Install the libsecret package."
command -v flatpak >/dev/null 2>&1 ||
    fail "Flatpak is not installed."

if ! COMFY_CLOUD_API_KEY="$(
    secret-tool lookup service comfy-cloud key api
)"; then
    fail "Unable to retrieve the Comfy Cloud API key from GNOME Keyring."
fi

if [[ -z "$COMFY_CLOUD_API_KEY" ]]; then
    fail "Comfy Cloud API key not found in GNOME Keyring."
fi

export COMFY_CLOUD_API_KEY
exec flatpak run org.gimp.GIMP "$@"
