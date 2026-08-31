#!/usr/bin/env bash
set -euo pipefail

# Build script to produce a single-file Python executable for the backend
# Requires: pyinstaller installed in the current Python environment
# Usage: ./build-backend.sh

PYINSTALLER_CMD=${PYINSTALLER_CMD:-}
NAME=${NAME:-yellu-backend}
OUT_DIR=src-tauri/target
DIST_DIR=dist

echo "Preparing build environment for backend..."

# Find pyinstaller: use provided PYINSTALLER_CMD, system pyinstaller, or create a venv and install it
if [ -n "$PYINSTALLER_CMD" ]; then
	PYINSTALLER="$PYINSTALLER_CMD"
elif command -v pyinstaller >/dev/null 2>&1; then
	PYINSTALLER="pyinstaller"
else
	echo "PyInstaller not found, creating virtualenv and installing it locally..."
	VENV_DIR=.venv-pyinstaller
	python3 -m venv "$VENV_DIR"
	# shellcheck disable=SC1091
	source "$VENV_DIR/bin/activate"
	pip install --upgrade pip setuptools wheel
	pip install pyinstaller
	PYINSTALLER="$VENV_DIR/bin/pyinstaller"
fi

echo "Building backend with PyInstaller..."
$PYINSTALLER --onefile backend/main.py --name "$NAME"

mkdir -p "$OUT_DIR"

# Move the built executable (handles platform-specific suffix)
if [ -f "$DIST_DIR/$NAME" ]; then
	mv "$DIST_DIR/$NAME" "$OUT_DIR/" || true
elif [ -f "$DIST_DIR/$NAME"".exe" ]; then
	mv "$DIST_DIR/$NAME"".exe" "$OUT_DIR/" || true
else
	echo "Warning: built artifact not found in $DIST_DIR. Check PyInstaller output." >&2
fi

echo "Backend built: $OUT_DIR/$NAME"

# Note: on Windows the executable will be $NAME.exe; adapt as needed when building cross-platform.
