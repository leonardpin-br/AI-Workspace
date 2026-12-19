#!/usr/bin/env bash

set -euo pipefail

UVX="${UVX:-/home/john/.pyenv/versions/3.13.15/bin/uvx}"
SCRIBUS="${SCRIBUS:-/home/john/Applications/scribus-1.7.4-linux-x86_64.AppImage}"

if [[ ! -x "$UVX" ]]; then
    printf 'uvx executable not found or not executable: %s\n' "$UVX" >&2
    exit 1
fi

if [[ ! -x "$SCRIBUS" ]]; then
    printf 'Scribus executable not found or not executable: %s\n' "$SCRIBUS" >&2
    exit 1
fi

BRIDGE="$("$UVX" --with 'mcp<2' scribus-mcp --print-bridge-path)"

if [[ ! -f "$BRIDGE" ]]; then
    printf 'Scribus MCP bridge not found: %s\n' "$BRIDGE" >&2
    exit 1
fi

printf 'Bridge: %s\n' "$BRIDGE"

exec env -u QT_PLUGIN_PATH \
    -u QT_QPA_PLATFORM_PLUGIN_PATH \
    QT_QPA_PLATFORM=xcb \
    "$SCRIBUS" \
    --console -py "$BRIDGE"
