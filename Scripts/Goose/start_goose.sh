#!/bin/bash

set -euo pipefail

# Load Goose environment variables
ENV_FILE="$HOME/.config/environment.d/90-goose.conf"

if [[ ! -f "$ENV_FILE" ]]; then
    notify-send "Goose" \
        "Environment configuration file not found."
    exit 1
fi

set -a
source "$ENV_FILE"
set +a

# Retrieve Comfy Cloud API key from GNOME Keyring
if ! COMFY_API_KEY="$(
    secret-tool lookup \
        service comfyui \
        application goose \
        key api
)"; then
    notify-send "Goose" \
        "Unable to retrieve Comfy Cloud API Key from GNOME Keyring."
    exit 1
fi

if [[ -z "$COMFY_API_KEY" ]]; then
    notify-send "Goose" \
        "Comfy Cloud API Key not found in GNOME Keyring."
    exit 1
fi

export COMFY_API_KEY

# Launch Goose Desktop
exec /usr/lib/Goose/Goose "$@"