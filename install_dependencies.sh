#!/bin/bash
set -e

echo "══════════════════════════════════════════════"
echo " Voiass — System Dependencies Installer"
echo "══════════════════════════════════════════════"

echo "[1/3] Installing system packages..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3-tk python3-dev portaudio19-dev libportaudio2 xdotool

echo "[2/3] Creating Python virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

echo "[3/3] Installing Python dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo ""
echo "══════════════════════════════════════════════"
echo " ✅  Installation complete!"
echo ""
echo " Run the app:"
echo "   source .venv/bin/activate && python voiass_app.py"
echo "══════════════════════════════════════════════"
