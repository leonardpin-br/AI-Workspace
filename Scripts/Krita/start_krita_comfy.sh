#!/bin/bash

set -e

export KRITA_COMFYUI_API_KEY="$(
    secret-tool lookup \
        service comfyui \
        application krita \
        key api
)"

if [[ -z "$KRITA_COMFYUI_API_KEY" ]]; then
    notify-send "Krita ComfyUI" \
        "API Key not found in GNOME Keyring."
    exit 1
fi

exec flatpak run org.kde.krita "$@"