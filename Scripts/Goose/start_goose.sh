#!/usr/bin/env bash

set -euo pipefail

fail() {
    local message="$1"
    printf 'ERROR: %s\n' "$message" >&2
    if command -v notify-send >/dev/null 2>&1; then
        notify-send "Goose" "$message"
    fi
    exit 1
}

ENV_FILE="$HOME/.config/environment.d/90-goose.conf"

if [[ ! -r "$ENV_FILE" ]]; then
    fail "Environment configuration file not found or not readable: $ENV_FILE"
fi

command -v secret-tool >/dev/null 2>&1 ||
    fail "secret-tool is not installed. Install the libsecret package."

# The environment file is user-managed shell configuration containing exports.
set -a
# shellcheck source=/dev/null
source "$ENV_FILE"
set +a

if ! COMFY_API_KEY="$(
    secret-tool lookup service comfyui application goose key api
)"; then
    fail "Unable to retrieve the Comfy Cloud API key from GNOME Keyring."
fi

if [[ -z "$COMFY_API_KEY" ]]; then
    fail "Comfy Cloud API key not found in GNOME Keyring."
fi

export COMFY_API_KEY
exec /usr/lib/Goose/Goose "$@"
