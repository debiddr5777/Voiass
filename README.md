<div align="center">
  <img src="icon.png" width="128" height="128" alt="Voiass Icon"/>
  <h1>🎙️ Voiass</h1>
  <p><strong>A sleek, always-on-top Voice Assistant Typer for Linux.</strong></p>
  
  [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
  [![Platform: Linux](https://img.shields.io/badge/Platform-Linux-green.svg)]()
  [![Built with PyQt5](https://img.shields.io/badge/UI-PyQt5-orange.svg)]()
</div>

<br/>

Voiass is a highly polished, floating voice-to-text assistant designed specifically for Ubuntu/Linux. It acts as an "always-on-top" bubble that listens to your speech, transcribes it flawlessly using AI, and directly pastes the text into any application you are currently using. 

With its frameless Apple-style UI, hardware antialiasing, and native Wayland/X11 support, it provides a premium dictation experience out of the box.

---

## ✨ Features

- **🚀 Bubble-First Design:** Renders as a tiny 56px floating bubble to save screen real estate. Click to expand into a sleek, dark-mode panel.
- **🎙️ Global Hotkey:** Press `F9` from *anywhere* in your OS to instantly start and stop recording.
- **⚡ Auto-Typing:** Transcribes your speech and instantly types it into your active window (browser, code editor, chat, etc.).
- **🧠 AI Improvisation:** Toggle the "AI" switch to automatically fix grammar, remove stuttering, and enhance clarity using the Google Gemini 2.0 SDK.
- **🎛️ Dual Modes:** 
  - **Append Mode:** Perfect for long writing sessions. It remembers your previous sentences and builds paragraphs smoothly.
  - **Fresh Mode:** Clears the slate every time you hit record.
- **🔒 Private Transcription:** Uses `faster-whisper` (Base.EN INT8) running 100% locally on your CPU. No cloud audio uploads.

---

## 📸 Screenshots

*(Add your screenshots here)*

---

## 🛠️ Installation

You can install Voiass system-wide on Ubuntu/Debian using the pre-built `.deb` package.

1. Download the latest `.deb` file from the [Releases](#) tab.
2. Open your terminal and install it:
   ```bash
   sudo dpkg -i voiass_1.0_amd64.deb
   ```
3. Launch it from your application menu!

---

## 💻 Building from Source

To build your own `.deb` package or run it from the source code:

### 1. Install System Dependencies
```bash
sudo apt update
sudo apt install -y python3-venv portaudio19-dev xdotool xclip
```

### 2. Set up the Environment
```bash
./install_dependencies.sh
```

### 3. Run Locally
```bash
source .venv/bin/activate
python voiass_app.py
```

### 4. Build the `.deb` Package
```bash
./build_deb.sh
```

---

## 🔧 Troubleshooting

- **Crash on Dragging?** Make sure you are using the latest PyQt5 version included in the repo.
- **Double Pasting?** The F9 hotkey incorporates a strict 500ms debounce to prevent Wayland/X11 rapid-fire key bounce bugs.
- **AI Toggle won't turn on?** You must paste a valid Gemini API key when prompted. Get one for free from [Google AI Studio](https://aistudio.google.com/).

---

## 📄 License
MIT License. Feel free to fork, modify, and distribute.
