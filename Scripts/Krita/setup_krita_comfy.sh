#!/bin/bash

set -euo pipefail

# --------------------------------------------------
# Configuration
# --------------------------------------------------

APP_ID="org.kde.krita"

BASE_DIR="/home/john/AI-Workspace"

SCRIPT_DIR="$BASE_DIR/Scripts/Krita"
LAUNCHER="$SCRIPT_DIR/krita_comfy.sh"

DESKTOP_DIR="$BASE_DIR/Config/Applications/Krita"
DESKTOP_FILE="$DESKTOP_DIR/org.kde.krita.desktop"

APPLICATIONS_DIR="/home/john/.local/share/applications"
DESKTOP_LINK="$APPLICATIONS_DIR/org.kde.krita.desktop"

# GNOME Keyring attributes
KEY_SERVICE="comfyui"
KEY_APPLICATION="krita"
KEY_NAME="api"

# --------------------------------------------------
# Check dependencies
# --------------------------------------------------

if ! command -v secret-tool >/dev/null 2>&1; then
    echo "ERROR: secret-tool is not installed."
    echo "Install it with: sudo dnf install libsecret"
    exit 1
fi

if ! command -v flatpak >/dev/null 2>&1; then
    echo "ERROR: Flatpak is not installed."
    exit 1
fi

# --------------------------------------------------
# 1. Store API key in GNOME Keyring
# --------------------------------------------------

echo
echo "Enter your Krita ComfyUI API Key:"
read -r -s API_KEY
echo

if [[ -z "$API_KEY" ]]; then
    echo "ERROR: API Key cannot be empty."
    exit 1
fi

if ! printf '%s' "$API_KEY" | secret-tool store \
    --label="Krita ComfyUI API Key" \
    service comfyui \
    application krita \
    key api; then

    echo "ERROR: Could not store API Key in GNOME Keyring."
    unset API_KEY
    exit 1
fi

unset API_KEY

echo "API Key successfully stored in GNOME Keyring."

# --------------------------------------------------
# 2. Create Krita launcher script
# --------------------------------------------------

mkdir -p "$SCRIPT_DIR"

cat > "$LAUNCHER" <<'EOF'
#!/bin/bash

set -e

export KRITA_COMFYUI_API_KEY="$(
    secret-tool lookup \
        service comfyui \
        application krita \
        key api
)"

if [[ -z "$KRITA_COMFYUI_API_KEY" ]]; then
    echo "ERROR: Krita ComfyUI API Key not found in GNOME Keyring." >&2
    exit 1
fi

exec flatpak run org.kde.krita "$@"
EOF

# --------------------------------------------------
# 3. Make launcher executable
# --------------------------------------------------

chmod 700 "$LAUNCHER"

echo "Krita launcher created: $LAUNCHER"

# --------------------------------------------------
# 4. Find and copy original desktop file
# --------------------------------------------------

SOURCE_DESKTOP=""

for candidate in \
    "/home/john/.local/share/flatpak/exports/share/applications/$APP_ID.desktop" \
    "/var/lib/flatpak/exports/share/applications/$APP_ID.desktop"
do
    if [[ -f "$candidate" ]]; then
        SOURCE_DESKTOP="$candidate"
        break
    fi
done

if [[ -z "$SOURCE_DESKTOP" ]]; then
    echo "ERROR: Could not find Krita's original desktop file."
    exit 1
fi

mkdir -p "$DESKTOP_DIR"

cp "$SOURCE_DESKTOP" "$DESKTOP_FILE"

echo "Desktop file copied from: $SOURCE_DESKTOP"

# --------------------------------------------------
# 5. Create symbolic link
# --------------------------------------------------

mkdir -p "$APPLICATIONS_DIR"

ln -sfn "$DESKTOP_FILE" "$DESKTOP_LINK"

echo "Desktop symbolic link created: $DESKTOP_LINK"

# --------------------------------------------------
# 6 and 7. Replace the first Exec= line
# --------------------------------------------------

if ! grep -q '^Exec=' "$DESKTOP_FILE"; then
    echo "ERROR: No Exec= line found in desktop file."
    exit 1
fi

sed -i '0,/^Exec=/{s|^Exec=.*|Exec=/home/john/AI-Workspace/Scripts/Krita/krita_comfy.sh %U|}' "$DESKTOP_FILE"

echo "Desktop Exec line updated."

# --------------------------------------------------
# 8. Remove old plaintext Flatpak override
# --------------------------------------------------

flatpak override --user \
    --unset-env=KRITA_COMFYUI_API_KEY \
    "$APP_ID"

echo "Old Flatpak environment override removed."

# --------------------------------------------------
# Finished
# --------------------------------------------------

echo
echo "=========================================="
echo " Krita ComfyUI configuration completed!"
echo "=========================================="
echo
echo "API Key:       GNOME Keyring"
echo "Launcher:      $LAUNCHER"
echo "Desktop file:  $DESKTOP_FILE"
echo "Desktop link:  $DESKTOP_LINK"
echo
echo "You can now launch Krita from the GNOME"
echo "applications menu."
echo