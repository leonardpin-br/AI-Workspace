#!/usr/bin/env bash

set -euo pipefail

fail() {
    local message="$1"
    printf 'ERROR: %s\n' "$message" >&2
    if command -v notify-send >/dev/null 2>&1; then
        notify-send "Blender Comfy Cloud" "$message"
    fi
    exit 1
}

command -v readlink >/dev/null 2>&1 ||
    fail "readlink is not installed. Install the coreutils package."
command -v secret-tool >/dev/null 2>&1 ||
    fail "secret-tool is not installed. Install the libsecret package."

if ! script_path="$(readlink -f -- "${BASH_SOURCE[0]}")"; then
    fail "Unable to resolve the Blender launcher path."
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

# Check if Blender is installed as Flatpak
if command -v flatpak >/dev/null 2>&1; then
    if flatpak list 2>/dev/null | grep -q "org.blender.Blender"; then
        exec flatpak run \
            --env=AI_WORKSPACE="$AI_WORKSPACE" \
            --env=COMFY_CLOUD_API_KEY="$COMFY_CLOUD_API_KEY" \
            --branch=stable \
            --arch=x86_64 \
            --command=blender \
            --file-forwarding \
            org.blender.Blender \
            -- "$@"
    else
        # Fall back to native Blender if Flatpak is not installed
        exec blender -- "$@"
    fi
else
    # Native Blender without Flatpak
    exec blender -- "$@"
fi
