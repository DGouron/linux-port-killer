#!/bin/bash
# Linux Port Killer - Installation Script

set -e

APP_NAME="linux-port-killer"
INSTALL_DIR="/opt/$APP_NAME"
DESKTOP_FILE="$HOME/.local/share/applications/$APP_NAME.desktop"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
DESKTOP_LINK="$HOME/Desktop/$APP_NAME.desktop"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}=== Linux Port Killer Installation ===${NC}"
echo

# Check for required dependencies
echo -e "${YELLOW}Checking dependencies...${NC}"

missing_deps=()

if ! python3 -c "import gi" 2>/dev/null; then
    missing_deps+=("python3-gi")
fi

if ! python3 -c "import gi; gi.require_version('Gtk', '3.0')" 2>/dev/null; then
    missing_deps+=("gir1.2-gtk-3.0")
fi

if ! python3 -c "import gi; gi.require_version('AppIndicator3', '0.1')" 2>/dev/null; then
    missing_deps+=("gir1.2-appindicator3-0.1")
fi

if [ ${#missing_deps[@]} -ne 0 ]; then
    echo -e "${RED}Missing dependencies: ${missing_deps[*]}${NC}"
    echo
    echo "Install them with:"
    echo "  sudo apt install ${missing_deps[*]}"
    echo
    exit 1
fi

echo -e "${GREEN}All dependencies OK${NC}"
echo

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Install to /opt (requires sudo)
echo -e "${YELLOW}Installing application to $INSTALL_DIR...${NC}"
sudo mkdir -p "$INSTALL_DIR"
sudo cp -r "$SCRIPT_DIR/src" "$INSTALL_DIR/"
sudo cp -r "$SCRIPT_DIR/assets" "$INSTALL_DIR/"
sudo cp "$SCRIPT_DIR/run.sh" "$INSTALL_DIR/"

# Set proper permissions (readable by all)
sudo chmod 755 "$INSTALL_DIR/run.sh"
sudo chmod -R 755 "$INSTALL_DIR/src"
sudo chmod -R 755 "$INSTALL_DIR/assets"

# Install icon
echo -e "${YELLOW}Installing icon...${NC}"
mkdir -p "$ICON_DIR"
cp "$SCRIPT_DIR/assets/linux-port-killer.svg" "$ICON_DIR/"

# Update icon cache
if command -v gtk-update-icon-cache &> /dev/null; then
    gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
fi

# Install .desktop file to applications menu
echo -e "${YELLOW}Installing menu entry...${NC}"
mkdir -p "$HOME/.local/share/applications"
cp "$SCRIPT_DIR/linux-port-killer.desktop" "$DESKTOP_FILE"
chmod +x "$DESKTOP_FILE"

# Create desktop shortcut
echo -e "${YELLOW}Creating desktop shortcut...${NC}"
if [ -d "$HOME/Desktop" ]; then
    cp "$SCRIPT_DIR/linux-port-killer.desktop" "$DESKTOP_LINK"
    chmod +x "$DESKTOP_LINK"
    # Mark as trusted (for GNOME)
    if command -v gio &> /dev/null; then
        gio set "$DESKTOP_LINK" metadata::trusted true 2>/dev/null || true
    fi
    echo -e "${GREEN}Desktop shortcut created${NC}"
elif [ -d "$HOME/Bureau" ]; then
    DESKTOP_LINK="$HOME/Bureau/$APP_NAME.desktop"
    cp "$SCRIPT_DIR/linux-port-killer.desktop" "$DESKTOP_LINK"
    chmod +x "$DESKTOP_LINK"
    if command -v gio &> /dev/null; then
        gio set "$DESKTOP_LINK" metadata::trusted true 2>/dev/null || true
    fi
    echo -e "${GREEN}Raccourci Bureau créé${NC}"
fi

# Update desktop database
if command -v update-desktop-database &> /dev/null; then
    update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
fi

echo
echo -e "${GREEN}=== Installation complete! ===${NC}"
echo
echo "You can now:"
echo "  - Find 'Port Killer' in your application menu"
echo "  - Double-click the desktop shortcut"
echo "  - Run: $INSTALL_DIR/run.sh"
echo
echo "To uninstall, run: ./uninstall.sh"
