#!/bin/bash

UVX="/home/john/.pyenv/versions/3.13.15/bin/uvx"

BRIDGE="$("$UVX" --with 'mcp<2' scribus-mcp --print-bridge-path)"

echo "Bridge: $BRIDGE"

env -u QT_PLUGIN_PATH \
    -u QT_QPA_PLATFORM_PLUGIN_PATH \
    QT_QPA_PLATFORM=xcb \
    /home/john/Applications/scribus-1.7.4-linux-x86_64.AppImage \
    --console -py "$BRIDGE"