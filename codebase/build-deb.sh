#!/bin/bash
set -euo pipefail

# ─── ctxpack .deb build script ────────────────────────────────
# Builds a self-contained Debian package with bundled venv.
# All dependencies are pre-installed in /opt/ctxpack/venv.
# System depends only on python3 (>= 3.11).
# ──────────────────────────────────────────────────────────────

PKG_NAME="ctxpack"
PKG_VERSION="0.1.0-4"
STAGING="debian/ctxpack"
OPT_DIR="${STAGING}/opt/ctxpack"
VENV_DIR="${OPT_DIR}/venv"
BIN_DIR="${STAGING}/usr/bin"
SHELL_DIR="${STAGING}/usr/share/ctxpack/shells"
DOC_DIR="${STAGING}/usr/share/doc/ctxpack"
CONTROL_DIR="${STAGING}/DEBIAN"

cd "$(dirname "$0")"

echo "==> Cleaning previous build..."
rm -rf "${STAGING}" dist build *.egg-info .rebuilt_venv 2>/dev/null || true

echo "==> Creating self-contained venv..."
python3 -m venv .rebuilt_venv
.rebuilt_venv/bin/pip install --quiet --upgrade pip 2>&1 | tail -1
.rebuilt_venv/bin/pip install --quiet . 2>&1 | tail -1
.rebuilt_venv/bin/pip install --quiet build 2>&1 | tail -1

echo "==> Building wheel for metadata..."
.rebuilt_venv/bin/python3 -m build --wheel 2>&1 | tail -3

echo "==> Creating staging directories..."
mkdir -p "${OPT_DIR}" "${BIN_DIR}" "${SHELL_DIR}" "${DOC_DIR}"

echo "==> Copying venv to staging..."
cp -r .rebuilt_venv "${VENV_DIR}"

echo "==> Removing build/compile artifacts from staging..."
rm -rf "${VENV_DIR}"/lib/python*/site-packages/pip* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/setuptools* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/pkg_resources 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/build 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/build-*.dist-info 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/pyproject_hooks* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/ast_serialize* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/ast_serialize-*.dist-info 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/mypy* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/mypy_extensions* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/pathspec* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/librt* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/_pytest 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/pytest* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/pluggy* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/iniconfig* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/coverage* 2>/dev/null || true
rm -rf "${VENV_DIR}"/lib/python*/site-packages/ruff* 2>/dev/null || true
find "${VENV_DIR}" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "${VENV_DIR}" -name "*.pyc" -delete 2>/dev/null || true

echo "==> Keeping venv symlinks intact (dpkg-deb handles them)..."

echo "==> Creating CLI wrapper..."
PY_VER=$(ls "${VENV_DIR}/bin/python3."* 2>/dev/null | head -1 | xargs basename)
if [ -z "$PY_VER" ]; then
    PY_VER="python3"
fi
cat > "${BIN_DIR}/ctxpack" << SCRIPT
#!/bin/bash
exec /opt/ctxpack/venv/bin/${PY_VER} -m ctxpack.cli "\$@"
SCRIPT
chmod 755 "${BIN_DIR}/ctxpack"
ln -sf ctxpack "${BIN_DIR}/ctxpack-cli"

echo "==> Installing shell scripts..."
mkdir -p "${SHELL_DIR}"
cp shells/ctxpack.bash "${SHELL_DIR}/" 2>/dev/null || true
cp shells/ctxpack.zsh "${SHELL_DIR}/" 2>/dev/null || true
cp shells/ctxpack.fish "${SHELL_DIR}/" 2>/dev/null || true
cp shells/ctxpack.ps1 "${SHELL_DIR}/" 2>/dev/null || true

echo "==> Installing docs..."
mkdir -p "${DOC_DIR}"
cp README.md "${DOC_DIR}/" 2>/dev/null || true
cp LICENSE "${DOC_DIR}/" 2>/dev/null || true
gzip -9 -n -f "${DOC_DIR}/README.md" 2>/dev/null || true
gzip -9 -n -f "${DOC_DIR}/LICENSE" 2>/dev/null || true

echo "==> Creating DEBIAN control files..."
mkdir -p "${CONTROL_DIR}"
cp debian/control "${CONTROL_DIR}/control"
cp debian/postinst "${CONTROL_DIR}/postinst"
cp debian/prerm "${CONTROL_DIR}/prerm"
chmod 755 "${CONTROL_DIR}/postinst"
chmod 755 "${CONTROL_DIR}/prerm"

echo "==> Installing changelog..."
mkdir -p "${DOC_DIR}"
cp debian/changelog "${DOC_DIR}/changelog" 2>/dev/null || true
gzip -9 -n -f "${DOC_DIR}/changelog" 2>/dev/null || true

echo "==> Normalizing permissions..."
find "${STAGING}" -type d -exec chmod 755 {} +
find "${STAGING}" -type f -exec chmod 644 {} +
find "${BIN_DIR}" -type f -exec chmod 755 {} +
find "${BIN_DIR}" -type l -exec chmod 755 {} +
find "${CONTROL_DIR}" -type f -name "postinst" -exec chmod 755 {} +
find "${CONTROL_DIR}" -type f -name "prerm" -exec chmod 755 {} +

echo "==> Calculating installed size..."
INSTALLED_SIZE=$(du -sk "${STAGING}" | cut -f1)
sed -i "s/^Installed-Size:.*/Installed-Size: ${INSTALLED_SIZE}/" "${CONTROL_DIR}/control" 2>/dev/null || true

echo "==> Building .deb package..."
DEB_FILE="${PKG_NAME}_${PKG_VERSION}_all.deb"
dpkg-deb --build --root-owner-group "${STAGING}" "${DEB_FILE}" 2>&1

mv "${DEB_FILE}" "debian/${DEB_FILE}" 2>/dev/null || true

echo ""
echo "─── BUILD COMPLETE ───"
echo "Package: ${DEB_FILE}"
ls -lh "debian/${DEB_FILE}" 2>/dev/null || ls -lh "${DEB_FILE}"

echo ""
echo "─── PACKAGE INFO ───"
dpkg-deb --info "debian/${DEB_FILE}" 2>/dev/null || true

echo ""
echo "─── CONTENTS ───"
dpkg-deb --contents "debian/${DEB_FILE}" 2>/dev/null | head -40
echo "..."

echo "==> Cleaning up..."
rm -rf .rebuilt_venv
echo "Done."
