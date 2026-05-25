#!/bin/bash
set -euo pipefail

DEB_FILE="ctxpack_0.1.0-4_all.deb"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "==> Installing ctxpack via .deb..."

if dpkg -l ctxpack 2>/dev/null | grep -q ^ii; then
    echo "Removing previous ctxpack installation..."
    sudo dpkg --purge ctxpack 2>/dev/null || true
fi

echo "Installing .deb package..."
sudo dpkg -i "${SCRIPT_DIR}/debian/${DEB_FILE}" 2>&1

if command -v ctxpack &>/dev/null; then
    echo ""
    echo "✓ ctxpack installed successfully!"
    echo ""
    ctxpack --help
else
    echo "✗ Installation failed."
    exit 1
fi
