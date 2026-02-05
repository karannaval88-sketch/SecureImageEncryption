import os
import socket
import struct
import time
import uuid
import tempfile
import shutil
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, 
    QFrame, QGridLayout, QListWidget, QListWidgetItem, QFileDialog, 
    QProgressBar, QStackedWidget, QDialog, QGraphicsOpacityEffect, 
    QGraphicsDropShadowEffect, QLineEdit
)
from PySide6.QtCore import (
    Qt, Signal, QThread, QTimer, QPropertyAnimation, QEasingCurve, 
    QParallelAnimationGroup, QSequentialAnimationGroup, Property, QSize, QPoint
)
from PySide6.QtGui import (
    QFont, QPixmap, QIcon, QPainter, QPainterPath, QColor, 
    QRadialGradient, QBrush, QPen, QDesktopServices
)
from PySide6.QtCore import QUrl

# CRYPTO
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(BASE_DIR, "assets", "icons")

BROADCAST_PORT = 5005
TRANSFER_PORT = 5006
CHUNK_SIZE = 4096 * 16 

def get_hostname():
    return socket.gethostname()

# =========================================================================
# 🛠️ PREMIUM UI COMPONENTS
# =========================================================================

class CachedBackground(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._cache = None

    def paintEvent(self, event):
        if self.width() <= 0 or self.height() <= 0: return
        painter = QPainter(self)
        try:
            if self._cache is None or self._cache.size() != self.size():
                self._cache = QPixmap(self.size())
                self._cache.fill(Qt.transparent)
                cache = QPainter(self._cache)
                try:
                    center = QPoint(self.width() * 0.5, self.height() * 0.6)
                    radius = max(self.width(), self.height()) * 0.7
                    radial = QRadialGradient(center, radius)
                    radial.setColorAt(0.0, QColor("#132a45"))
                    radial.setColorAt(0.65, QColor("#0a1426"))
                    radial.setColorAt(1.0, QColor("#040812"))
                    cache.fillRect(self.rect(), QBrush(radial))
                finally:
                    cache.end()
            painter.drawPixmap(0, 0, self._cache)
        finally:
            painter.end()

class PremiumButton(QPushButton):
    def __init__(self, text, parent=None, is_success=False, is_secondary=False):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(45)
        self.update_style(is_success, is_secondary)

    def update_style(self, is_success=False, is_secondary=False):
        if is_success:
            base, text_c, border, hover = "rgba(16, 185, 129, 0.1)", "#34d399", "rgba(16, 185, 129, 0.3)", "rgba(16, 185, 129, 0.2)"
        elif is_secondary:
            base, text_c, border, hover = "rgba(255, 255, 255, 0.05)", "#cbd5e1", "rgba(255, 255, 255, 0.1)", "rgba(255, 255, 255, 0.1)"
        else:
            base, text_c, border, hover = "rgba(56, 189, 248, 0.1)", "#38bdf8", "rgba(56, 189, 248, 0.3)", "rgba(56, 189, 248, 0.2)"

        self.setStyleSheet(f"""
            QPushButton {{ background-color: {base}; color: {text_c}; border: 1px solid {border}; border-radius: 12px; font-weight: 700; font-size: 14px; }}
            QPushButton:hover {{ background-color: {hover}; border: 1px solid {text_c}; border-color: {text_c if not is_secondary else '#94a3b8'}; }}
            QPushButton:pressed {{ background-color: {base}; border: 2px solid {text_c}; padding-top: 2px; }}
            QPushButton:disabled {{ background-color: rgba(148, 163, 184, 0.1); color: rgba(148, 163, 184, 0.5); border: 1px solid rgba(148, 163, 184, 0.2); }}
        """)

class BreathingDropZone(QLabel):
    clicked = Signal()
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedSize(280, 320)
        self.setWordWrap(True)
        self._glow_alpha = 0 
        self._border_color = QColor("rgba(255, 255, 255, 0.2)")
        self._is_active = False
        self.setStyleSheet("background: rgba(255, 255, 255, 0.03); border-radius: 20px; color: #cbd5e1; font-weight: 600; font-size: 14px; border: none; padding: 10px;")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton: self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if not self._is_active:
            pen = QPen(self._border_color); pen.setWidth(2); pen.setStyle(Qt.DashLine)
            painter.setPen(pen); painter.setBrush(Qt.NoBrush)
            rect = self.rect().adjusted(2, 2, -2, -2)
            painter.drawRoundedRect(rect, 20, 20)
        if self._glow_alpha > 0 and not self._is_active:
            glow_pen = QPen(QColor(56, 189, 248, self._glow_alpha)); glow_pen.setWidth(3)
            painter.setPen(glow_pen); painter.drawRoundedRect(rect, 20, 20)
        painter.end()

    def get_glow_alpha(self): return self._glow_alpha
    def set_glow_alpha(self, val): self._glow_alpha = val; self.update()
    glowAlpha = Property(int, get_glow_alpha, set_glow_alpha)
    
    def set_active(self, active):
        self._is_active = active
        if active: 
            self.setStyleSheet("background: transparent; border: 3px solid #38bdf8; border-radius: 20px; color: #ffffff; padding: 10px;")
        else: 
            self.setStyleSheet("background: rgba(255, 255, 255, 0.03); border-radius: 20px; color: #cbd5e1; font-weight: 600; font-size: 14px; border: none; padding: 10px;")
        self.update()

    def show_preview(self, file_path):
        if not file_path or not os.path.exists(file_path): return
        if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')):
            pix = QPixmap(file_path)
            if not pix.isNull():
                scaled = pix.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.setPixmap(scaled)
                self.setText("") 
                self.set_active(True)
                return
        self.setPixmap(QPixmap())
        self.setText(f"FILE SELECTED:\n\n{os.path.basename(file_path)}")
        self.set_active(True)

class AnimUtils:
    @staticmethod
    def fade_in_lift(widget, duration=600, delay=0):
        eff = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(eff)
        eff.setOpacity(0)
        a_fade = QPropertyAnimation(eff, b"opacity")
        a_fade.setStartValue(0); a_fade.setEndValue(1); a_fade.setDuration(duration); a_fade.setEasingCurve(QEasingCurve.OutCubic)
        group = QSequentialAnimationGroup(widget)
        group.addPause(delay); group.addAnimation(a_fade); group.start(QPropertyAnimation.DeleteWhenStopped)

    @staticmethod
    def pulse_glow_property(widget):
        anim = QPropertyAnimation(widget, b"glowAlpha")
        anim.setStartValue(0); anim.setKeyValueAt(0.5, 200); anim.setEndValue(0)
        anim.setDuration(3000); anim.setLoopCount(-1); anim.setEasingCurve(QEasingCurve.InOutSine); anim.start()
        return anim

class ModernMessageBox(QDialog):
    def __init__(self, title, message, parent=None, is_confirm=False):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        layout = QVBoxLayout(self); layout.setContentsMargins(20, 20, 20, 20)
        container = QFrame(); container.setFixedWidth(360)
        container.setStyleSheet("background: rgba(15, 23, 42, 0.95); border-radius: 16px; border: 1px solid rgba(255,255,255,0.1);")
        shadow = QGraphicsDropShadowEffect(self); shadow.setBlurRadius(20); shadow.setColor(QColor(0,0,0,150)); shadow.setOffset(0,5)
        container.setGraphicsEffect(shadow)
        
        inner = QVBoxLayout(container); inner.setSpacing(15); inner.setContentsMargins(24, 24, 24, 24)
        t = QLabel(title); t.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8; background: transparent; border: none;"); t.setAlignment(Qt.AlignCenter)
        m = QLabel(message); m.setStyleSheet("font-size: 14px; color: #cbd5e1; background: transparent; border: none;"); m.setWordWrap(True); m.setAlignment(Qt.AlignCenter)
        
        btn_layout = QHBoxLayout(); btn_layout.setSpacing(10)
        if is_confirm:
            no = PremiumButton("Decline", is_secondary=True); no.clicked.connect(self.reject)
            yes = PremiumButton("Accept", is_success=True); yes.clicked.connect(self.accept)
            btn_layout.addWidget(no); btn_layout.addWidget(yes)
        else:
            ok = PremiumButton("OK"); ok.clicked.connect(self.accept)
            btn_layout.addWidget(ok)
            
        inner.addWidget(t); inner.addWidget(m); inner.addLayout(btn_layout)
        layout.addWidget(container)

class ModernInputBox(QDialog):
    def __init__(self, title, label_text, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.text_value = None
        layout = QVBoxLayout(self); layout.setContentsMargins(20, 20, 20, 20)
        container = QFrame(); container.setFixedWidth(360)
        container.setStyleSheet("background: rgba(15, 23, 42, 0.95); border-radius: 16px; border: 1px solid rgba(255,255,255,0.1);")
        inner = QVBoxLayout(container); inner.setSpacing(15); inner.setContentsMargins(24, 24, 24, 24)
        t = QLabel(title); t.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8; background: transparent; border: none;"); t.setAlignment(Qt.AlignCenter)
        l = QLabel(label_text); l.setStyleSheet("font-size: 14px; color: #cbd5e1; background: transparent; border: none;")
        self.inp = QLineEdit(); self.inp.setPlaceholderText("e.g. 192.168.1.5"); self.inp.setStyleSheet("background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 10px; color: white;")
        
        btns = QHBoxLayout()
        cancel = PremiumButton("Cancel", is_secondary=True); cancel.clicked.connect(self.reject)
        ok = PremiumButton("OK"); ok.clicked.connect(self.submit)
        btns.addWidget(cancel); btns.addWidget(ok)
        
        inner.addWidget(t); inner.addWidget(l); inner.addWidget(self.inp); inner.addLayout(btns)
        layout.addWidget(container)

    def submit(self): self.text_value = self.inp.text(); self.accept()

# =========================================================================
# 📡 NETWORKING WORKERS
# =========================================================================

class Beacon(QThread):
    def __init__(self, username, unique_id):
        super().__init__()
        self.username = username; self.unique_id = unique_id; self.running = True
    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        msg = f"SIE_DISCOVERY:{self.username}:{self.unique_id}".encode()
        while self.running:
            try:
                sock.sendto(msg, ('255.255.255.255', BROADCAST_PORT))
                sock.sendto(msg, ('127.0.0.1', BROADCAST_PORT))
                time.sleep(1.5)
            except: pass
        sock.close()
    def stop(self): self.running = False; self.wait()

class Scanner(QThread):
    user_found = Signal(str, str, str)
    def __init__(self, my_unique_id):
        super().__init__()
        self.my_unique_id = my_unique_id; self.running = True
    def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if os.name == 'nt': sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: sock.bind(('0.0.0.0', BROADCAST_PORT)); sock.settimeout(1.0)
        except: return
        while self.running:
            try:
                data, addr = sock.recvfrom(1024)
                msg = data.decode()
                if msg.startswith("SIE_DISCOVERY:"):
                    parts = msg.split(":")
                    if len(parts) >= 3 and parts[2] != self.my_unique_id:
                        self.user_found.emit(parts[1], addr[0], parts[2])
            except socket.timeout: continue
            except: pass
        sock.close()
    def stop(self): self.running = False; self.wait()

class SenderWorker(QThread):
    progress = Signal(int); status = Signal(str); error = Signal(str)
    # ✅ FIX: Renamed signal to avoid conflict with built-in finished()
    transfer_complete = Signal() 

    def __init__(self, target_ip, filepath):
        super().__init__()
        self.ip = target_ip; self.filepath = filepath
    def run(self):
        try:
            filename = os.path.basename(self.filepath)
            filesize = os.path.getsize(self.filepath)
            session_key = get_random_bytes(32)
            cipher = AES.new(session_key, AES.MODE_EAX)
            
            self.status.emit("Connecting...")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10); sock.connect((self.ip, TRANSFER_PORT))
            
            header = f"REQ:{filename}:{filesize}".encode()
            sock.send(struct.pack("i", len(header)) + header)
            
            self.status.emit("Waiting for acceptance...")
            sock.settimeout(None)
            response = sock.recv(1024).decode()
            if response != "ACCEPT":
                self.error.emit("Declined"); sock.close(); return

            self.status.emit("Sending Encrypted...")
            sock.send(session_key); sock.send(cipher.nonce)
            
            sent = 0
            with open(self.filepath, "rb") as f:
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk: break
                    sock.sendall(cipher.encrypt(chunk))
                    sent += len(chunk)
                    self.progress.emit(int((sent / filesize) * 100))
            
            sock.sendall(cipher.digest())
            self.status.emit("Sent Successfully!")
            # ✅ FIX: Emit custom signal
            self.transfer_complete.emit()
            sock.close()
        except Exception as e: self.error.emit(f"Error: {str(e)}")

class ReceiverWorker(QThread):
    request_received = Signal(str, str, str); progress = Signal(int); status = Signal(str); file_ready = Signal(str, str)
    def __init__(self):
        super().__init__()
        self.sock = None; self.running = True; self.conn = None; self.accept_transfer = False; self.wait_for_user = True
    def run(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name == 'nt': self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: self.sock.bind(('0.0.0.0', TRANSFER_PORT)); self.sock.listen(1); self.sock.settimeout(1.0)
        except: self.status.emit("Port Busy"); return
        self.status.emit(f"Ready: {get_hostname()}")
        
        while self.running:
            try:
                self.conn, addr = self.sock.accept(); self.conn.settimeout(None)
                header_len = struct.unpack("i", self.conn.recv(4))[0]
                header = self.conn.recv(header_len).decode()
                
                if header.startswith("REQ:"):
                    parts = header.split(":"); filename = parts[1]; filesize = int(parts[2])
                    self.wait_for_user = True
                    self.request_received.emit(addr[0], filename, str(filesize))
                    
                    while self.wait_for_user and self.running: self.msleep(100)
                    if not self.running: break
                    
                    if not self.accept_transfer:
                        self.conn.send("DECLINE".encode()); self.conn.close(); self.status.emit("Declined"); continue
                        
                    self.conn.send("ACCEPT".encode())
                    session_key = self.conn.recv(32); nonce = self.conn.recv(16)
                    cipher = AES.new(session_key, AES.MODE_EAX, nonce=nonce)
                    
                    self.status.emit("Receiving...")
                    temp_path = os.path.join(tempfile.gettempdir(), f"sie_{uuid.uuid4().hex}_{filename}")
                    received = 0
                    with open(temp_path, "wb") as f:
                        while received < filesize:
                            remaining = filesize - received
                            data = self.conn.recv(min(CHUNK_SIZE, remaining))
                            if not data: break
                            f.write(cipher.decrypt(data))
                            received += len(data)
                            self.progress.emit(int((received / filesize) * 100))
                    
                    try: cipher.verify(self.conn.recv(16)); self.status.emit("Saved"); self.file_ready.emit(temp_path, filename)
                    except: self.status.emit("Integrity Error")
                self.conn.close(); self.running = False
            except socket.timeout: continue
            except Exception: pass
    def user_response(self, accepted): self.accept_transfer = accepted; self.wait_for_user = False
    def stop(self): self.running = False; self.wait(); self.sock.close()

# =========================================================================
# 🚀 TRANSFER WINDOW (STANDARDIZED)
# =========================================================================

class TransferWindow(QWidget):
    back_signal = Signal()

    def __init__(self):
        super().__init__()
        self.unique_id = uuid.uuid4().hex[:8]
        self.selected_file = None
        self.temp_received_file = None
        self.last_saved_path = None
        self.original_filename = None
        self.beacon = None
        self.scanner = None
        self.recv_worker = None
        self.found_devices_ids = set()
        self.init_ui()

    def init_ui(self):
        self.bg = CachedBackground(self)
        self.bg.lower()
        
        grid = QGridLayout(self)
        grid.setContentsMargins(0,0,0,0)
        grid.setRowStretch(0, 1); grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1); grid.setColumnStretch(2, 1)

        # COMPACT GLASS CARD
        self.card = QFrame(); self.card.setObjectName("card"); self.card.setFixedWidth(850)
        self.card.setStyleSheet("""
            #card {
                background-color: rgba(30, 41, 59, 0.4); 
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-top: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 24px;
            }
        """)

        layout = QVBoxLayout(self.card); layout.setContentsMargins(20, 20, 20, 20); layout.setSpacing(10)

        # Header
        title = QLabel("Secure Share"); title.setFont(QFont("Segoe UI", 26, QFont.Bold)); title.setStyleSheet("color: white; border: none; background: transparent;"); title.setAlignment(Qt.AlignCenter)
        desc = QLabel("Transfer files instantly to devices on local network."); desc.setStyleSheet("color: #94a3b8; font-size: 14px; border: none; background: transparent;"); desc.setAlignment(Qt.AlignCenter)
        layout.addWidget(title); layout.addWidget(desc); layout.addSpacing(10)

        # Tabs
        tabs_layout = QHBoxLayout(); tabs_layout.setSpacing(15)
        self.btn_send_mode = PremiumButton("Send File"); self.btn_send_mode.clicked.connect(lambda: self.switch_mode("send"))
        self.btn_recv_mode = PremiumButton("Receive File", is_secondary=True); self.btn_recv_mode.clicked.connect(lambda: self.switch_mode("recv"))
        tabs_layout.addWidget(self.btn_send_mode); tabs_layout.addWidget(self.btn_recv_mode)
        layout.addLayout(tabs_layout)

        # Content Stack
        self.stack = QStackedWidget()
        
        # --- SEND PAGE ---
        self.page_send = QWidget()
        l_send = QHBoxLayout(self.page_send); l_send.setSpacing(30); l_send.setContentsMargins(0, 20, 0, 0)
        
        left_col = QVBoxLayout(); left_col.setAlignment(Qt.AlignTop)
        self.preview_send = BreathingDropZone("No File Selected"); self.preview_send.clicked.connect(self.select_file)
        self.anim_send = AnimUtils.pulse_glow_property(self.preview_send)
        btn_sel = PremiumButton("Select File", is_secondary=True); btn_sel.clicked.connect(self.select_file)
        left_col.addWidget(self.preview_send); left_col.addSpacing(10); left_col.addWidget(btn_sel)
        
        right_col = QVBoxLayout()
        lbl_dev = QLabel("Nearby Devices"); lbl_dev.setStyleSheet("color: #cbd5e1; font-weight: bold; font-size: 14px; border: none;")
        self.btn_refresh = PremiumButton("Scan", is_secondary=True); self.btn_refresh.setFixedSize(80, 30); self.btn_refresh.clicked.connect(self.start_scanning)
        h_dev = QHBoxLayout(); h_dev.addWidget(lbl_dev); h_dev.addStretch(); h_dev.addWidget(self.btn_refresh)
        
        self.list_devices = QListWidget()
        self.list_devices.setStyleSheet("background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 5px; color: white;")
        self.list_devices.itemClicked.connect(self.device_selected)
        
        self.btn_manual = QPushButton("Manual IP"); self.btn_manual.setCursor(Qt.PointingHandCursor); self.btn_manual.setStyleSheet("color: #94a3b8; border: none; background: transparent; text-decoration: underline;")
        self.btn_manual.clicked.connect(self.manual_ip_input)
        
        self.btn_action_send = PremiumButton("Send to Device"); self.btn_action_send.setEnabled(False); self.btn_action_send.clicked.connect(self.start_sending)
        
        right_col.addLayout(h_dev); right_col.addWidget(self.list_devices); right_col.addWidget(self.btn_manual, alignment=Qt.AlignRight); right_col.addSpacing(10); right_col.addWidget(self.btn_action_send)
        l_send.addLayout(left_col); l_send.addLayout(right_col)
        self.stack.addWidget(self.page_send)

        # --- RECEIVE PAGE ---
        self.page_recv = QWidget()
        l_recv = QVBoxLayout(self.page_recv); l_recv.setAlignment(Qt.AlignCenter); l_recv.setSpacing(20)
        
        self.status_icon = BreathingDropZone("Waiting..."); self.status_icon.setText("Receive Mode\nOFF")
        self.anim_recv = AnimUtils.pulse_glow_property(self.status_icon)
        self.status_icon.clicked.connect(self.open_saved_file)
        
        self.lbl_recv_status = QLabel("Ready to start receiving..."); self.lbl_recv_status.setStyleSheet("color: #94a3b8; font-size: 14px; border: none;")
        self.lbl_recv_status.setAlignment(Qt.AlignCenter)
        
        self.btn_toggle_recv = PremiumButton("Start Listening", is_success=True); self.btn_toggle_recv.setFixedWidth(300); self.btn_toggle_recv.clicked.connect(self.toggle_receive_mode)
        
        self.btn_save_file = PremiumButton("Save File", is_success=True); self.btn_save_file.setFixedWidth(300); self.btn_save_file.hide(); self.btn_save_file.clicked.connect(self.save_final_file)
        self.btn_open_file = PremiumButton("Open File", is_secondary=True); self.btn_open_file.setFixedWidth(300); self.btn_open_file.hide(); self.btn_open_file.clicked.connect(self.open_saved_file)
        self.btn_close_action = QPushButton("Receive Another"); self.btn_close_action.setStyleSheet("color: #94a3b8; background: transparent; border: none; text-decoration: underline;"); self.btn_close_action.hide(); self.btn_close_action.clicked.connect(self.reset_ui)

        l_recv.addWidget(self.status_icon, alignment=Qt.AlignCenter); l_recv.addWidget(self.lbl_recv_status); l_recv.addWidget(self.btn_toggle_recv, alignment=Qt.AlignCenter); l_recv.addWidget(self.btn_save_file, alignment=Qt.AlignCenter); l_recv.addWidget(self.btn_open_file, alignment=Qt.AlignCenter); l_recv.addWidget(self.btn_close_action, alignment=Qt.AlignCenter)
        self.stack.addWidget(self.page_recv)

        layout.addWidget(self.stack)
        
        # Progress & Back
        self.progress = QProgressBar(); self.progress.setTextVisible(False); self.progress.setFixedHeight(4); self.progress.hide()
        self.progress.setStyleSheet("QProgressBar { background: #1e293b; border-radius: 2px; } QProgressBar::chunk { background: #38bdf8; border-radius: 2px; }")
        
        btn_back = QPushButton("Back to Dashboard"); btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.setStyleSheet("QPushButton { background: transparent; color: #94a3b8; border: none; font-size: 13px; margin-top: 5px; } QPushButton:hover { color: white; text-decoration: underline; }")
        btn_back.clicked.connect(self.go_back)
        
        layout.addWidget(self.progress); layout.addWidget(btn_back, alignment=Qt.AlignCenter)
        grid.addWidget(self.card, 1, 1)
        
        AnimUtils.fade_in_lift(self.card, delay=50)

    # --- EVENTS ---
    def resizeEvent(self, event): self.bg.setGeometry(0,0,self.width(),self.height()); super().resizeEvent(event)
    
    def switch_mode(self, mode):
        self.stop_all_threads()
        if mode == "send":
            self.stack.setCurrentIndex(0)
            self.btn_send_mode.update_style(is_secondary=False)
            self.btn_recv_mode.update_style(is_secondary=True)
            self.start_scanning()
        else:
            self.stack.setCurrentIndex(1)
            self.btn_send_mode.update_style(is_secondary=True)
            self.btn_recv_mode.update_style(is_secondary=False)
            self.status_icon.setText("Receive Mode\nOFF"); self.status_icon.set_active(False)
            self.btn_toggle_recv.setText("Start Listening")
    
    def select_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select File")
        if path:
            self.selected_file = path
            self.preview_send.show_preview(path)
            self.anim_send.stop()

    def start_scanning(self):
        self.list_devices.clear(); self.found_devices_ids = set()
        if self.scanner: self.scanner.stop()
        self.scanner = Scanner(self.unique_id)
        self.scanner.user_found.connect(self.add_device_to_list)
        self.scanner.start()
        
    def add_device_to_list(self, name, ip, uid):
        if uid not in self.found_devices_ids:
            self.found_devices_ids.add(uid)
            item = QListWidgetItem(f"{name} ({ip})"); item.setData(Qt.UserRole, ip)
            self.list_devices.addItem(item)

    def device_selected(self, item):
        self.btn_action_send.setEnabled(True)
        self.btn_action_send.setText(f"Send to {item.text().split('(')[0]}")

    def manual_ip_input(self):
        dlg = ModernInputBox("Manual IP", "Enter Receiver IP:", self)
        if dlg.exec():
            ip = dlg.text_value
            if ip:
                self.list_devices.addItem(QListWidgetItem(f"Manual ({ip})"))
                self.list_devices.item(self.list_devices.count()-1).setData(Qt.UserRole, ip)

    def start_sending(self):
        if not self.selected_file: return
        ip = self.list_devices.currentItem().data(Qt.UserRole)
        self.progress.show()
        self.btn_action_send.setEnabled(False) # Disable to prevent double click
        self.sender = SenderWorker(ip, self.selected_file)
        self.sender.progress.connect(self.progress.setValue)
        self.sender.status.connect(lambda s: self.btn_action_send.setText(s))
        
        # ✅ FIX: Connect CUSTOM signal, NOT standard finished()
        self.sender.transfer_complete.connect(self.on_send_finished)
        
        self.sender.error.connect(lambda e: (ModernMessageBox("Error", e, self).exec(), self.reset_ui()))
        self.sender.start()

    def on_send_finished(self):
        # ✅ FIX: Show Success Message then Refresh
        dlg = ModernMessageBox("Success", "File has been sent successfully!", self)
        dlg.exec()
        self.reset_ui()

    def toggle_receive_mode(self):
        if self.beacon:
            self.stop_all_threads()
            self.btn_toggle_recv.setText("Start Listening")
            self.lbl_recv_status.setText("Idle")
            self.status_icon.setText("Receive Mode\nOFF"); self.status_icon.set_active(False)
        else:
            self.beacon = Beacon(get_hostname(), self.unique_id); self.beacon.start()
            self.recv_worker = ReceiverWorker()
            self.recv_worker.request_received.connect(self.ask_accept)
            self.recv_worker.progress.connect(lambda v: (self.progress.show(), self.progress.setValue(v)))
            self.recv_worker.status.connect(self.lbl_recv_status.setText)
            self.recv_worker.file_ready.connect(self.on_file_transfer_done)
            self.recv_worker.start()
            self.btn_toggle_recv.setText("Stop Listening")
            self.status_icon.setText("Listening..."); self.status_icon.set_active(True)

    def ask_accept(self, ip, name, size):
        if ModernMessageBox("Incoming File", f"Accept {name} ({size} bytes)?", self, True).exec():
            self.recv_worker.user_response(True)
        else:
            self.recv_worker.user_response(False)

    def on_file_transfer_done(self, path, name):
        self.temp_received_file = path; self.original_filename = name
        self.btn_toggle_recv.hide(); self.btn_save_file.show()
        self.status_icon.show_preview(path)

    def save_final_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save File", self.original_filename)
        if path:
            shutil.copy2(self.temp_received_file, path)
            self.last_saved_path = path
            ModernMessageBox("Saved", "File Saved!", self).exec()
            self.stop_all_threads(); self.btn_save_file.hide(); self.btn_open_file.show(); self.btn_close_action.show()

    def open_saved_file(self):
        target_path = self.last_saved_path if self.last_saved_path else self.temp_received_file
        if target_path and os.path.exists(target_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(target_path))

    def on_error(self, msg): ModernMessageBox("Error", msg, self).exec(); self.reset_ui()

    def stop_all_threads(self):
        if self.beacon: self.beacon.stop(); self.beacon = None
        if self.scanner: self.scanner.stop(); self.scanner = None
        if self.recv_worker: self.recv_worker.stop(); self.recv_worker = None

    def go_back(self):
        self.stop_all_threads()
        self.back_signal.emit()

    def reset_ui(self):
        """Safe reset of all UI elements"""
        try:
            self.progress.setValue(0); self.progress.hide()
            
            # Reset Sender
            self.btn_action_send.setEnabled(True)
            self.btn_action_send.setText("Send to Device")
            
            if hasattr(self, 'preview_send'):
                self.preview_send.setPixmap(QPixmap()) 
                self.preview_send.setText("No File Selected")
                self.preview_send.set_active(False)
                if hasattr(self, 'anim_send'): self.anim_send.start()
            
            self.selected_file = None
            self.last_saved_path = None
            
            # Reset Receiver
            self.btn_toggle_recv.show()
            self.btn_save_file.hide()
            self.btn_open_file.hide()
            self.btn_close_action.hide()
            
            if hasattr(self, 'status_icon'):
                self.status_icon.setPixmap(QPixmap())
                self.status_icon.setText("Receive Mode\nOFF")
                self.status_icon.set_active(False)
            
            self.lbl_recv_status.setText("Ready to start receiving...")
            
        except Exception as e:
            print(f"Reset UI Error: {e}")