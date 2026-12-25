#!/usr/bin/env bash

set -euo pipefail

fail() {
    local message="$1"
    printf 'ERROR: %s\n' "$message" >&2
    if command -v notify-send >/dev/null 2>&1; then
        notify-send "Inkscape Comfy Cloud" "$message"
    fi
    exit 1
}

command -v readlink >/dev/null 2>&1 ||
    fail "readlink is not installed. Install the coreutils package."
command -v secret-tool >/dev/null 2>&1 ||
    fail "secret-tool is not installed. Install the libsecret package."
command -v flatpak >/dev/null 2>&1 ||
    fail "Flatpak is not installed."

if ! script_path="$(readlink -f -- "${BASH_SOURCE[0]}")"; then
    fail "Unable to resolve the Inkscape launcher path."
fi
script_dir="$(dirname -- "$script_path")"
AI_WORKSPACE="$(cd -- "$script_dir/../.." && pwd -P)"
export AI_WORKSPACE

if ! COMFY_CLOUD_API_KEY="$(
    secret-tool lookup service comfy-cloud key api
)"; then
    fail "Unable to retrieve the Comfy Cloud API key from GNOME Keyring."
fi

if [[ -z "$COMFY_CLOUD_API_KEY" ]]; then
    fail "Comfy Cloud API key not found in GNOME Keyring."
fi

export COMFY_CLOUD_API_KEY
exec flatpak run \
    --env=AI_WORKSPACE="$AI_WORKSPACE" \
    --env=COMFY_CLOUD_API_KEY="$COMFY_CLOUD_API_KEY" \
    --command=inkscape org.inkscape.Inkscape "$@"
