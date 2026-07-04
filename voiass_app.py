"""
Voiass — Voice Assistant Typer (PyQt5 Ultra-Smooth Edition)
Apple-style UI using native Qt framework for perfect anti-aliasing, 
flawless transparency without black boxes, and true native performance.
"""

import sys
import os
import time
import subprocess
import sounddevice as sd
import soundfile as sf

from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QTextEdit, QFrame, QInputDialog, QLineEdit)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize
from PyQt5.QtGui import QCursor, QFont, QIcon

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

from faster_whisper import WhisperModel
from pynput import keyboard

try:
    from google import genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

# ══════════════════════════════════════════════════════════════════════════
#  WORKER THREADS (keeps GUI smooth)
# ══════════════════════════════════════════════════════════════════════════
class RecordThread(QThread):
    finished_signal = pyqtSignal()
    error_signal = pyqtSignal(str)

    def __init__(self, filename, samplerate, channels):
        super().__init__()
        self.filename = filename
        self.samplerate = samplerate
        self.channels = channels
        self.is_recording = False

    def run(self):
        self.is_recording = True
        try:
            with sf.SoundFile(self.filename, mode="w", samplerate=self.samplerate,
                              channels=self.channels, subtype="PCM_16") as f:
                with sd.InputStream(samplerate=self.samplerate, channels=self.channels) as s:
                    while self.is_recording:
                        data, _ = s.read(self.samplerate // 10)
                        f.write(data)
        except Exception as e:
            self.error_signal.emit(str(e))
            return
        self.finished_signal.emit()

    def stop(self):
        self.is_recording = False


class TranscribeThread(QThread):
    result_signal = pyqtSignal(str)
    ai_signal = pyqtSignal(str)
    status_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    finished_all_signal = pyqtSignal()

    def __init__(self, model, filename, ai_enabled, api_key):
        super().__init__()
        self.model = model
        self.filename = filename
        self.ai_enabled = ai_enabled
        self.api_key = api_key

    def run(self):
        try:
            self.status_signal.emit("Transcribing...")
            segs, _ = self.model.transcribe(self.filename, beam_size=5, vad_filter=True)
            text = " ".join(s.text for s in segs).strip()
            
            if os.path.exists(self.filename):
                os.remove(self.filename)
                
            if not text:
                self.error_signal.emit("No speech detected")
                self.finished_all_signal.emit()
                return

            self.result_signal.emit(text)
            
            if self.ai_enabled and self.api_key and HAS_GENAI:
                self.status_signal.emit("AI improving...")
                try:
                    c = genai.Client(api_key=self.api_key)
                    r = c.models.generate_content(
                        model="gemini-2.0-flash",
                        contents=f"Fix grammar, remove repetitions, improve clarity. Output ONLY improved text.\n\nText: {text}")
                    self.ai_signal.emit(r.text.strip())
                except Exception as e:
                    self.error_signal.emit(f"AI Error: {str(e)}")

        except Exception as e:
            self.error_signal.emit(f"Error: {str(e)}")
        finally:
            self.finished_all_signal.emit()


class LoadModelThread(QThread):
    loaded_signal = pyqtSignal(object)
    error_signal = pyqtSignal(str)

    def run(self):
        try:
            model = WhisperModel("base.en", device="cpu", compute_type="int8")
            self.loaded_signal.emit(model)
        except Exception as e:
            self.error_signal.emit(str(e))


# ══════════════════════════════════════════════════════════════════════════
#  MAIN APPLICATION WINDOW
# ══════════════════════════════════════════════════════════════════════════
class VoiassApp(QWidget):
    def __init__(self):
        super().__init__()
        
        # This completely destroys the OS borders and enables flawless transparency
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.model = None
        self.api_key = ""
        self.append_mode = True
        self.is_expanded = False
        self.is_recording = False
        self.tmp_file = "/tmp/voiass_temp.wav"
        self.drag_pos = None
        self.last_hotkey_time = 0
        
        self.init_ui()
        
        # Load whisper in background so GUI pops up instantly
        self.load_thread = LoadModelThread()
        self.load_thread.loaded_signal.connect(self.on_model_loaded)
        self.load_thread.error_signal.connect(self.on_model_error)
        self.load_thread.start()
        
        # Global F9 hotkey
        self.hotkey_listener = keyboard.GlobalHotKeys({"<f9>": self.trigger_hotkey})
        self.hotkey_listener.start()
        
        # Start in bubble mode
        self.show_bubble()

    def trigger_hotkey(self):
        # Prevent double-firing from key bounce (500ms debounce)
        now = time.time()
        if now - self.last_hotkey_time < 0.5:
            return
        self.last_hotkey_time = now
        
        # Safely route the background hotkey signal to the Qt main thread
        QTimer.singleShot(0, self.toggle_recording)

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 10, 10, 10)
        
        # ── 1. The Floating Bubble ──
        self.bubble = QPushButton("", self)
        self.bubble.setFixedSize(64, 64)
        self.bubble.setIcon(QIcon(resource_path("icon.png")))
        self.bubble.setIconSize(QSize(64, 64))
        self.bubble.setCursor(QCursor(Qt.PointingHandCursor))
        self.bubble.clicked.connect(self.show_panel)
        self.bubble.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 32px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.1); }
        """)
        self.layout.addWidget(self.bubble, alignment=Qt.AlignRight | Qt.AlignBottom)
        
        # ── 2. The Expanded Panel ──
        self.panel = QFrame(self)
        self.panel.setStyleSheet("""
            QFrame#MainPanel {
                background-color: #1c1c1e;
                border-radius: 14px;
                border: 1px solid #38383a;
            }
        """)
        self.panel.setObjectName("MainPanel")
        self.panel_layout = QVBoxLayout(self.panel)
        self.panel_layout.setContentsMargins(16, 16, 16, 16)
        self.panel_layout.setSpacing(12)
        
        # Apple-style Top Bar
        top_bar = QHBoxLayout()
        title = QLabel("🎙 Voiass", self.panel)
        title.setStyleSheet("color: #ffffff; font-size: 15px; font-weight: bold;")
        top_bar.addWidget(title)
        top_bar.addStretch()
        
        btn_minimize = QPushButton("━", self.panel)
        btn_minimize.setFixedSize(24, 24)
        btn_minimize.clicked.connect(self.show_bubble)
        btn_minimize.setStyleSheet("QPushButton { background: transparent; color: #98989d; font-size: 14px; font-weight: bold; } QPushButton:hover { color: #ff9f0a; }")
        
        btn_close = QPushButton("✕", self.panel)
        btn_close.setFixedSize(24, 24)
        btn_close.clicked.connect(self.close_app)
        btn_close.setStyleSheet("QPushButton { background: transparent; color: #98989d; font-size: 14px; font-weight: bold; } QPushButton:hover { color: #ff453a; }")
        
        top_bar.addWidget(btn_minimize)
        top_bar.addWidget(btn_close)
        self.panel_layout.addLayout(top_bar)
        
        # Status Label
        self.status_lbl = QLabel("⏳ Loading model...", self.panel)
        self.status_lbl.setStyleSheet("color: #98989d; font-size: 12px;")
        self.panel_layout.addWidget(self.status_lbl)
        
        # Modes & AI Toggle
        mode_layout = QHBoxLayout()
        
        self.btn_append = QPushButton("➕ Append", self.panel)
        self.btn_append.setCheckable(True)
        self.btn_append.setChecked(True)
        self.btn_append.clicked.connect(lambda: self.set_mode(True))
        
        self.btn_fresh = QPushButton("🔄 Fresh", self.panel)
        self.btn_fresh.setCheckable(True)
        self.btn_fresh.clicked.connect(lambda: self.set_mode(False))
        
        seg_style = """
            QPushButton {
                background-color: #3a3a3c; color: #ffffff;
                border: 1px solid #38383a; padding: 6px 12px; font-size: 12px;
            }
            QPushButton:checked {
                background-color: #0a84ff; border: 1px solid #0a84ff;
            }
        """
        self.btn_append.setStyleSheet(seg_style + "QPushButton { border-top-left-radius: 6px; border-bottom-left-radius: 6px; }")
        self.btn_fresh.setStyleSheet(seg_style + "QPushButton { border-top-right-radius: 6px; border-bottom-right-radius: 6px; }")
        
        mode_layout.addWidget(self.btn_append)
        mode_layout.addWidget(self.btn_fresh)
        mode_layout.setSpacing(0)
        mode_layout.addStretch()
        
        if HAS_GENAI:
            self.btn_ai = QPushButton("✨ AI: OFF", self.panel)
            self.btn_ai.setCheckable(True)
            self.btn_ai.clicked.connect(self.toggle_ai)
            self.btn_ai.setStyleSheet("""
                QPushButton { background-color: #3a3a3c; color: #ffffff; border-radius: 6px; padding: 6px 12px; font-size: 12px; }
                QPushButton:checked { background-color: #bf5af2; }
            """)
            mode_layout.addWidget(self.btn_ai)
            
        self.panel_layout.addLayout(mode_layout)
        
        # Text Cards
        self.orig_box = self.create_text_card("📝 Transcription", "#0a84ff", self.copy_orig)
        self.panel_layout.addWidget(self.orig_box)
        
        self.ai_box = self.create_text_card("✨ AI Improved", "#bf5af2", self.copy_ai)
        self.ai_box.hide()
        self.panel_layout.addWidget(self.ai_box)
        
        # Record Button
        self.btn_record = QPushButton("Record", self.panel)
        self.btn_record.setEnabled(False)
        self.btn_record.clicked.connect(self.toggle_recording)
        self.btn_record.setStyleSheet("""
            QPushButton {
                background-color: #0a84ff; color: #ffffff; border-radius: 8px;
                font-size: 14px; font-weight: bold; padding: 10px;
            }
            QPushButton:hover { background-color: #0070e0; }
            QPushButton:disabled { background-color: #3a3a3c; color: #98989d; }
        """)
        self.panel_layout.addWidget(self.btn_record)
        
        # Footer
        footer = QLabel("Press F9 to record from anywhere", self.panel)
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #636366; font-size: 11px;")
        self.panel_layout.addWidget(footer)
        
        self.layout.addWidget(self.panel)

    def create_text_card(self, title_text, accent_color, copy_callback):
        card = QFrame(self.panel)
        card.setStyleSheet("QFrame { background-color: #2c2c2e; border-radius: 8px; }")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(12, 8, 12, 12)
        
        top = QHBoxLayout()
        lbl = QLabel(title_text, card)
        lbl.setStyleSheet("color: #98989d; font-size: 12px; font-weight: bold;")
        
        btn_copy = QPushButton("📋 Copy", card)
        btn_copy.clicked.connect(copy_callback)
        btn_copy.setCursor(QCursor(Qt.PointingHandCursor))
        btn_copy.setStyleSheet(f"""
            QPushButton {{ background-color: #3a3a3c; color: {accent_color}; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: bold; }}
            QPushButton:hover {{ background-color: #4a4a4c; }}
        """)
        
        top.addWidget(lbl)
        top.addStretch()
        top.addWidget(btn_copy)
        
        text_edit = QTextEdit(card)
        text_edit.setAcceptRichText(False)
        text_edit.setStyleSheet("QTextEdit { background-color: #1c1c1e; color: #ffffff; border: 1px solid #38383a; border-radius: 6px; padding: 6px; font-size: 13px; }")
        text_edit.setFixedHeight(75)
        
        card.text_edit = text_edit
        c_layout.addLayout(top)
        c_layout.addWidget(text_edit)
        return card

    # ── State & Layout Logic ──
    def set_mode(self, is_append):
        self.append_mode = is_append
        self.btn_append.setChecked(is_append)
        self.btn_fresh.setChecked(not is_append)

    def toggle_ai(self):
        if self.btn_ai.isChecked():
            if not self.api_key:
                key, ok = QInputDialog.getText(self, "API Key", "Enter Gemini API Key:", QLineEdit.Password)
                if ok and key.strip(): self.api_key = key.strip()
                else: self.btn_ai.setChecked(False); return
            
            self.btn_ai.setText("✨ AI: ON")
            self.ai_box.show()
        else:
            self.btn_ai.setText("✨ AI: OFF")
            self.ai_box.hide()
        self.adjustSize()

    def show_bubble(self):
        self.panel.hide()
        self.bubble.show()
        self.is_expanded = False
        self.adjustSize()
        # Ensure it stays on screen corners perfectly
        sw = QApplication.desktop().screenGeometry().width()
        sh = QApplication.desktop().screenGeometry().height()
        self.move(sw - 100, sh - 150)

    def show_panel(self):
        self.bubble.hide()
        self.panel.show()
        self.is_expanded = True
        self.adjustSize()

    # ── Draggable Window Logic ──
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and hasattr(self, 'drag_pos') and self.drag_pos is not None:
            self.move(event.globalPos() - self.drag_pos)
            event.accept()

    # ── Model & Processing ──
    def on_model_loaded(self, model):
        self.model = model
        self.status_lbl.setText("✅ Ready")
        self.status_lbl.setStyleSheet("color: #30d158;")
        self.btn_record.setEnabled(True)

    def on_model_error(self, err):
        self.status_lbl.setText(f"Model Error: {err}")
        self.status_lbl.setStyleSheet("color: #ff453a;")

    def toggle_recording(self):
        if not self.model: return
        if not self.is_expanded: self.show_panel()
        (self.stop_recording if self.is_recording else self.start_recording)()

    def start_recording(self):
        self.is_recording = True
        self.btn_record.setText("⏹ Stop Recording")
        self.btn_record.setStyleSheet("QPushButton { background-color: #ff453a; color: #ffffff; border-radius: 8px; font-size: 14px; font-weight: bold; padding: 10px; } QPushButton:hover { background-color: #e03a30; }")
        
        # Give the bubble a red glow when recording
        self.bubble.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 69, 58, 0.2);
                border: 2px solid #ff453a;
                border-radius: 32px;
            }
        """)
        
        self.status_lbl.setText("🔴 Recording...")
        self.status_lbl.setStyleSheet("color: #ff453a;")
        
        if not self.append_mode:
            self.orig_box.text_edit.clear()
            self.ai_box.text_edit.clear()
            
        if os.path.exists(self.tmp_file):
            try: os.remove(self.tmp_file)
            except: pass
            
        self.rec_thread = RecordThread(self.tmp_file, 16000, 1)
        self.rec_thread.finished_signal.connect(self.on_recording_finished)
        self.rec_thread.error_signal.connect(self.on_recording_error)
        self.rec_thread.start()

    def stop_recording(self):
        self.is_recording = False
        if hasattr(self, 'rec_thread'): self.rec_thread.stop()

    def on_recording_error(self, err):
        self.status_lbl.setText(f"❌ Mic error: {err}")
        self.status_lbl.setStyleSheet("color: #ff453a;")
        self.reset_record_btn()

    def on_recording_finished(self):
        # If the hotkey bounced and a new recording already started, ignore this stale thread.
        if self.is_recording:
            return
            
        self.status_lbl.setText("⏳ Transcribing...")
        self.status_lbl.setStyleSheet("color: #ff9f0a;")
        self.btn_record.setText("Transcribing...")
        self.btn_record.setEnabled(False)
        self.btn_record.setStyleSheet("QPushButton { background-color: #ff9f0a; color: #000000; border-radius: 8px; font-size: 14px; font-weight: bold; padding: 10px; }")
        
        self.tx_thread = TranscribeThread(self.model, self.tmp_file, HAS_GENAI and self.btn_ai.isChecked(), self.api_key)
        self.tx_thread.result_signal.connect(self.on_tx_result)
        self.tx_thread.ai_signal.connect(self.on_ai_result)
        self.tx_thread.status_signal.connect(lambda s: self.status_lbl.setText(s))
        self.tx_thread.error_signal.connect(lambda e: setattr(self, 'tx_err', True) or self.status_lbl.setStyleSheet("color: #ff453a;") or self.status_lbl.setText(e))
        self.tx_thread.finished_all_signal.connect(self.on_tx_finished)
        
        self.last_new_text = ""
        self.last_ai_text = ""
        self.tx_err = False
        self.tx_thread.start()

    def on_tx_result(self, text):
        self.last_new_text = text
        if self.append_mode:
            prev = self.orig_box.text_edit.toPlainText().strip()
            self.orig_box.text_edit.setPlainText((prev + " " + text).strip() if prev else text)
        else:
            self.orig_box.text_edit.setPlainText(text)

    def on_ai_result(self, text):
        self.last_ai_text = text
        self.ai_box.text_edit.setPlainText(text)

    def on_tx_finished(self):
        self.reset_record_btn()
        if not self.tx_err:
            self.status_lbl.setText("✅ Done")
            self.status_lbl.setStyleSheet("color: #30d158;")
            
            # The logic requested: paste *only* the new portion to active window
            final_to_paste = self.last_ai_text if (HAS_GENAI and self.btn_ai.isChecked() and self.last_ai_text) else self.last_new_text
            if final_to_paste: self.paste_text(final_to_paste)

    def reset_record_btn(self):
        self.btn_record.setText("Record")
        self.btn_record.setEnabled(True)
        self.btn_record.setStyleSheet("QPushButton { background-color: #0a84ff; color: #ffffff; border-radius: 8px; font-size: 14px; font-weight: bold; padding: 10px; } QPushButton:hover { background-color: #0070e0; }")
        
        self.bubble.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 32px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 0.1); }
        """)

    # ── Clipboard Native ──
    def copy_orig(self):
        t = self.orig_box.text_edit.toPlainText().strip()
        if t: QApplication.clipboard().setText(t); self.status_lbl.setText("📋 Copied Transcription")
    
    def copy_ai(self):
        t = self.ai_box.text_edit.toPlainText().strip()
        if t: QApplication.clipboard().setText(t); self.status_lbl.setText("📋 Copied AI Text")

    def paste_text(self, text):
        QApplication.clipboard().setText(text)
        
        # We must give the OS event loop a tiny fraction of a second to sync the clipboard
        # before we simulate Ctrl+V, otherwise it might paste the old clipboard content.
        def _do_paste():
            try:
                from pynput.keyboard import Controller, Key
                kb = Controller()
                with kb.pressed(Key.ctrl):
                    kb.press('v')
                    kb.release('v')
            except Exception:
                # Fallback to xdotool if pynput fails
                try: subprocess.run(["xdotool", "key", "--clearmodifiers", "ctrl+v"], timeout=3, check=False)
                except: pass
                
        QTimer.singleShot(150, _do_paste)

    def close_app(self):
        self.is_recording = False
        try: self.hotkey_listener.stop()
        except: pass
        self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Inter", 10))
    w = VoiassApp()
    w.show()
    sys.exit(app.exec_())
