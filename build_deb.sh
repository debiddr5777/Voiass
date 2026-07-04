#!/bin/bash
set -e

APP_NAME="voiass"
VERSION="1.1"
PKG_DIR="${APP_NAME}_${VERSION}_amd64"

echo "══════════════════════════════════════════════"
echo " Voiass — Debian Package Builder"
echo "══════════════════════════════════════════════"

source .venv/bin/activate

echo "[1/4] Building standalone binary with PyInstaller..."
pyinstaller --onefile --windowed \
    --name "$APP_NAME" \
    --hidden-import="ctranslate2" \
    --hidden-import="PyQt5" \
    --add-data "icon.png:." \
    --collect-all "faster_whisper" \
    --collect-all "ctranslate2" \
    voiass_app.py

echo "[2/4] Preparing package structure..."
rm -rf "$PKG_DIR"
mkdir -p "$PKG_DIR/DEBIAN"
mkdir -p "$PKG_DIR/usr/bin"
mkdir -p "$PKG_DIR/usr/share/applications"
mkdir -p "$PKG_DIR/usr/share/icons/hicolor/256x256/apps"

cat <<EOF > "$PKG_DIR/DEBIAN/control"
Package: $APP_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: amd64
Depends: portaudio19-dev, xdotool
Maintainer: Voiass Team
Description: Voiass — Voice Assistant Typer
 A floating voice assistant hoverboard that transcribes speech
 into text and types it directly into any active application.
 Features always-on-top, one-click copy, global F9 hotkey,
 and optional Gemini AI text improvisation.
EOF

echo "[3/4] Copying binary and creating .desktop entry..."
cp dist/"$APP_NAME" "$PKG_DIR/usr/bin/"

cat <<EOF > "$PKG_DIR/usr/share/applications/$APP_NAME.desktop"
[Desktop Entry]
Name=Voiass
Comment=Voice Assistant Typer — speak and type anywhere
Exec=/usr/bin/$APP_NAME
Icon=$APP_NAME
Terminal=false
Type=Application
Categories=Utility;AudioVideo;Accessibility;
Keywords=voice;speech;dictation;transcribe;
EOF

# Copy the high-quality AI generated icon
if [ -f "icon.png" ]; then
    cp icon.png "$PKG_DIR/usr/share/icons/hicolor/256x256/apps/$APP_NAME.png"
else
    echo "Warning: icon.png not found. The app will use a default system icon."
fi

echo "[4/4] Building .deb package..."
dpkg-deb --build "$PKG_DIR"

echo ""
echo "══════════════════════════════════════════════"
echo " ✅  Package created: ${PKG_DIR}.deb"
echo ""
echo " Install system-wide:"
echo "   sudo dpkg -i ./${PKG_DIR}.deb"
echo "══════════════════════════════════════════════"
