#!/bin/bash
# Linux Port Killer - Uninstallation Script

set -e

APP_NAME="linux-port-killer"
INSTALL_DIR="/opt/$APP_NAME"
DESKTOP_FILE="$HOME/.local/share/applications/$APP_NAME.desktop"
ICON_FILE="$HOME/.local/share/icons/hicolor/scalable/apps/$APP_NAME.svg"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}=== Linux Port Killer Uninstallation ===${NC}"
echo

# Kill running instances
if pgrep -f "linux-port-killer" > /dev/null 2>&1; then
    echo -e "${YELLOW}Stopping running instances...${NC}"
    pkill -f "linux-port-killer" 2>/dev/null || true
fi

# Remove installation directory
if [ -d "$INSTALL_DIR" ]; then
    echo -e "${YELLOW}Removing $INSTALL_DIR...${NC}"
    sudo rm -rf "$INSTALL_DIR"
fi

# Remove desktop file
if [ -f "$DESKTOP_FILE" ]; then
    echo -e "${YELLOW}Removing menu entry...${NC}"
    rm -f "$DESKTOP_FILE"
fi

# Remove icon
if [ -f "$ICON_FILE" ]; then
    echo -e "${YELLOW}Removing icon...${NC}"
    rm -f "$ICON_FILE"
fi

# Remove desktop shortcuts
for desktop_dir in "$HOME/Desktop" "$HOME/Bureau"; do
    if [ -f "$desktop_dir/$APP_NAME.desktop" ]; then
        echo -e "${YELLOW}Removing desktop shortcut...${NC}"
        rm -f "$desktop_dir/$APP_NAME.desktop"
    fi
done

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
fi

echo
echo -e "${GREEN}=== Uninstallation complete! ===${NC}"
