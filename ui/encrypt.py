import os
import hashlib
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QFrame, QGridLayout, QLineEdit, QComboBox, QFileDialog,
    QProgressBar, QDialog, QGraphicsOpacityEffect, QGraphicsDropShadowEffect
)
from PySide6.QtCore import (
    Qt, Signal, QTimer, QPropertyAnimation, QEasingCurve, QPoint,
    QParallelAnimationGroup, QSequentialAnimationGroup, QSize, Property, QRect
)
from PySide6.QtGui import (
    QFont, QPixmap, QIcon, QPainter, QPainterPath, QColor,
    QRadialGradient, QBrush, QPen
)

# ✅ CRYPTOGRAPHY IMPORTS
from Crypto.Cipher import AES, DES, PKCS1_OAEP
from Crypto.PublicKey import RSA
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# =========================================================================
# 🛠️ FIXED CORE COMPONENTS (GLASSMORPHISM STYLE)
# =========================================================================

# --- 1. BREATHING DROP ZONE ---
class BreathingDropZone(QLabel):
    clicked = Signal()

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedSize(320, 380)
        self.setObjectName("imagePreview")
        
        self._glow_alpha = 0
        self._border_color = QColor("rgba(255, 255, 255, 0.2)") # Glassy border
        self._is_active = False
        
        self.setStyleSheet("""
            background: rgba(255, 255, 255, 0.03);
            border-radius: 20px;
            color: #94a3b8;
            font-weight: 600;
            font-size: 14px;
            border: none;
        """)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        if not self._is_active:
            pen = QPen(self._border_color)
            pen.setWidth(2)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            rect = self.rect().adjusted(2, 2, -2, -2)
            painter.drawRoundedRect(rect, 20, 20)

        if self._glow_alpha > 0 and not self._is_active:
            glow_pen = QPen(QColor(56, 189, 248, self._glow_alpha))
            glow_pen.setWidth(3)
            glow_pen.setStyle(Qt.SolidLine)
            painter.setPen(glow_pen)
            painter.drawRoundedRect(rect, 20, 20)
        painter.end()

    def get_glow_alpha(self): return self._glow_alpha
    def set_glow_alpha(self, val):
        self._glow_alpha = val
        self.update()
    
    glowAlpha = Property(int, get_glow_alpha, set_glow_alpha)

    def set_active(self, active):
        self._is_active = active
        if active:
            self.setStyleSheet("background: transparent; border: 3px solid #38bdf8; border-radius: 20px;")
        else:
            self.setStyleSheet("background: rgba(255, 255, 255, 0.03); border-radius: 20px; color: #94a3b8; font-weight: 600; font-size: 14px; border: none;")
        self.update()

# --- 2. CACHED BACKGROUND ---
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
                cache_painter = QPainter(self._cache)
                try:
                    center = QPoint(self.width() * 0.5, self.height() * 0.6)
                    radius = max(self.width(), self.height()) * 0.7
                    radial = QRadialGradient(center, radius)
                    radial.setColorAt(0.0, QColor("#132a45"))
                    radial.setColorAt(0.65, QColor("#0a1426"))
                    radial.setColorAt(1.0, QColor("#040812"))
                    cache_painter.fillRect(self.rect(), QBrush(radial))
                finally:
                    cache_painter.end()
            painter.drawPixmap(0, 0, self._cache)
        finally:
            painter.end()

# --- 3. PREMIUM BUTTON ---
class PremiumButton(QPushButton):
    def __init__(self, text, parent=None, is_success=False, is_secondary=False):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(50)
        
        if is_success:
            base, text_c, border, hover = "rgba(16, 185, 129, 0.1)", "#34d399", "rgba(16, 185, 129, 0.3)", "rgba(16, 185, 129, 0.2)"
        elif is_secondary:
            base, text_c, border, hover = "rgba(255, 255, 255, 0.05)", "#cbd5e1", "rgba(255, 255, 255, 0.1)", "rgba(255, 255, 255, 0.1)"
        else:
            base, text_c, border, hover = "rgba(56, 189, 248, 0.1)", "#38bdf8", "rgba(56, 189, 248, 0.3)", "rgba(56, 189, 248, 0.2)"

        self.setStyleSheet(f"""
            QPushButton {{ background-color: {base}; color: {text_c}; border: 1px solid {border}; border-radius: 12px; font-weight: 700; font-size: 15px; }}
            QPushButton:hover {{ background-color: {hover}; border: 1px solid {text_c}; border-color: {text_c if not is_secondary else '#94a3b8'}; }}
            QPushButton:pressed {{ background-color: {base}; border: 2px solid {text_c}; padding-top: 2px; }}
            QPushButton:disabled {{ background-color: rgba(148, 163, 184, 0.1); color: rgba(148, 163, 184, 0.5); border: 1px solid rgba(148, 163, 184, 0.2); }}
        """)

# --- 4. ANIMATION UTILS ---
class AnimUtils:
    @staticmethod
    def fade_in_lift(widget, duration=600, delay=0):
        eff = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(eff)
        eff.setOpacity(0)
        a_fade = QPropertyAnimation(eff, b"opacity")
        a_fade.setStartValue(0)
        a_fade.setEndValue(1)
        a_fade.setDuration(duration)
        a_fade.setEasingCurve(QEasingCurve.OutCubic)
        group = QSequentialAnimationGroup(widget)
        group.addPause(delay)
        group.addAnimation(a_fade)
        group.start(QPropertyAnimation.DeleteWhenStopped)

    @staticmethod
    def pulse_glow_property(widget):
        anim = QPropertyAnimation(widget, b"glowAlpha")
        anim.setStartValue(0)
        anim.setKeyValueAt(0.5, 200)
        anim.setEndValue(0)
        anim.setDuration(3000)
        anim.setLoopCount(-1)
        anim.setEasingCurve(QEasingCurve.InOutSine)
        anim.start()
        return anim

# --- 5. CUSTOM MESSAGE BOX ---
class ModernMessageBox(QDialog):
    def __init__(self, title, message, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        container = QFrame()
        container.setFixedWidth(320)
        container.setStyleSheet("""
            background: rgba(15, 23, 42, 0.95); 
            border-radius: 16px; 
            border: 1px solid rgba(255,255,255,0.1);
        """)
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0,0,0,150))
        shadow.setOffset(0,5)
        container.setGraphicsEffect(shadow)

        inner = QVBoxLayout(container)
        inner.setSpacing(15); inner.setContentsMargins(24, 24, 24, 24)
        t = QLabel(title); t.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8; background: transparent; border: none;")
        t.setAlignment(Qt.AlignCenter)
        m = QLabel(message); m.setStyleSheet("font-size: 14px; color: #cbd5e1; background: transparent; border: none;"); m.setWordWrap(True)
        m.setAlignment(Qt.AlignCenter)
        b = PremiumButton("OK"); b.setFixedHeight(36); b.clicked.connect(self.accept)
        inner.addWidget(t); inner.addWidget(m); inner.addWidget(b)
        layout.addWidget(container)

# =========================================================================
# 🚀 MAIN ENCRYPT WINDOW (STANDARDIZED GLASSMORPHISM & TIGHT LAYOUT)
# =========================================================================

class EncryptWindow(QWidget):
    back_signal = Signal()

    def __init__(self):
        super().__init__()
        self.selected_file_path = None
        self.encrypted_data = None
        self.private_key_data = None
        self.init_ui()

    def init_ui(self):
        # 1. SETUP BACKGROUND
        self.bg = CachedBackground(self)
        self.bg.lower()
        
        # 2. MAIN LAYOUT
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setRowStretch(0, 1)
        grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(2, 1)

        # 3. GLASS CARD FRAME
        self.card = QFrame()
        self.card.setObjectName("card")
        self.card.setFixedWidth(900)
        # GLASSMORPHISM STYLE
        self.card.setStyleSheet("""
            #card {
                background-color: rgba(30, 41, 59, 0.4); 
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-top: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 24px;
            }
        """)

        # Main Vertical Layout
        main_card_layout = QVBoxLayout(self.card)
        main_card_layout.setContentsMargins(30, 30, 30, 30)
        main_card_layout.setSpacing(12) # Reduced spacing

        # --- HEADER ---
        title = QLabel("Encrypt Image")
        title.setFont(QFont("Segoe UI", 26, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent; border: none;")
        title.setAlignment(Qt.AlignCenter)
        
        desc = QLabel("Secure your visual data using military-grade encryption.")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94a3b8; font-size: 14px; background: transparent; border: none;")
        desc.setAlignment(Qt.AlignCenter)

        main_card_layout.addWidget(title)
        main_card_layout.addWidget(desc)
        main_card_layout.addSpacing(5) # Reduced gap

        # --- BODY (Two Columns) ---
        body_layout = QHBoxLayout()
        body_layout.setSpacing(30) # Reduced column gap

        # LEFT COLUMN (Image)
        left_layout = QVBoxLayout()
        left_layout.setAlignment(Qt.AlignTop)
        
        self.image_label = BreathingDropZone("No Image Selected")
        self.image_label.clicked.connect(self.select_image)
        self.pulse_anim = AnimUtils.pulse_glow_property(self.image_label)

        self.btn_select = PremiumButton(" Select Image File", is_secondary=True)
        self.btn_select.clicked.connect(self.select_image)

        left_layout.addWidget(self.image_label)
        left_layout.addSpacing(8) # Reduced spacing
        left_layout.addWidget(self.btn_select)

        # RIGHT COLUMN (Form)
        right_layout = QVBoxLayout()
        right_layout.addStretch(1) # Vertical center
        
        lbl_algo = QLabel("Encryption Algorithm")
        lbl_algo.setStyleSheet("color: #cbd5e1; font-weight: 700; font-size: 13px; background: transparent; border: none;")
        
        self.combo_algo = QComboBox()
        self.combo_algo.addItems(["AES-256 (Recommended)", "DES (Legacy)", "RSA (Hybrid)"])
        self.combo_algo.setCursor(Qt.PointingHandCursor)
        self.combo_algo.setFixedHeight(45)
        
        lbl_key = QLabel("Secret Key / Passphrase")
        lbl_key.setStyleSheet("color: #cbd5e1; font-weight: 700; font-size: 13px; background: transparent; border: none; margin-top: 5px;") # Tighter margin
        
        self.input_key = QLineEdit()
        self.input_key.setPlaceholderText("Enter a strong password...")
        self.input_key.setEchoMode(QLineEdit.Password)
        self.input_key.setFixedHeight(45)

        input_style = "background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 12px; padding: 0 15px; color: white; font-size: 14px;"
        self.combo_algo.setStyleSheet(f"QComboBox {{ {input_style} }} QComboBox::drop-down {{ border: none; }}")
        self.input_key.setStyleSheet(f"QLineEdit {{ {input_style} }} QLineEdit:focus {{ border: 1px solid #38bdf8; }}")

        # FIXED ACTION AREA
        self.action_container = QFrame()
        self.action_container.setFixedHeight(120)
        self.action_container.setStyleSheet("background: transparent; border: none;")
        action_layout = QVBoxLayout(self.action_container)
        action_layout.setContentsMargins(0,0,0,0)
        action_layout.setSpacing(10)

        self.btn_encrypt = PremiumButton("Encrypt Now")
        self.btn_encrypt.clicked.connect(self.start_encryption)

        self.btn_save = PremiumButton("Save Encrypted File", is_success=True)
        self.btn_save.hide()
        self.btn_save.clicked.connect(self.save_encrypted_file)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.setValue(0)
        self.progress.hide()
        self.progress.setStyleSheet("QProgressBar { background: #1e293b; border-radius: 2px; } QProgressBar::chunk { background: #38bdf8; border-radius: 2px; }")

        action_layout.addWidget(self.btn_encrypt)
        action_layout.addWidget(self.btn_save)
        action_layout.addWidget(self.progress)

        btn_back = QPushButton("Back to Dashboard")
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.setStyleSheet("""
            QPushButton { background: transparent; color: #94a3b8; border: none; font-size: 13px; margin-top: 5px; } 
            QPushButton:hover { color: white; text-decoration: underline; }
        """)
        btn_back.clicked.connect(self.back_signal.emit)

        right_layout.addWidget(lbl_algo)
        right_layout.addWidget(self.combo_algo)
        right_layout.addWidget(lbl_key)
        right_layout.addWidget(self.input_key)
        right_layout.addSpacing(15) # Reduced spacing before actions
        right_layout.addWidget(self.action_container)
        right_layout.addWidget(btn_back, alignment=Qt.AlignCenter)
        
        right_layout.addStretch(1) 

        body_layout.addLayout(left_layout)
        body_layout.addLayout(right_layout)

        main_card_layout.addLayout(body_layout)

        grid.addWidget(self.card, 1, 1)
        
        # Start Entry Animation
        AnimUtils.fade_in_lift(self.card, delay=50)

    # --- EVENT HANDLERS ---
    def resizeEvent(self, event):
        self.bg.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(event)

    # --- UI HELPERS ---
    def get_rounded_pixmap(self, pixmap, radius=20):
        size = pixmap.size()
        rounded = QPixmap(size)
        rounded.fill(Qt.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, size.width(), size.height(), radius, radius)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return rounded

    def select_image(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_name:
            self.selected_file_path = file_name
            pixmap = QPixmap(file_name)
            
            scaled_pixmap = pixmap.scaled(
                self.image_label.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
            )
            final_pixmap = scaled_pixmap.scaled(
                self.image_label.width(), self.image_label.height(),
                Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            rounded_pixmap = self.get_rounded_pixmap(final_pixmap, radius=18)

            self.image_label.setPixmap(rounded_pixmap)
            self.image_label.setText("")
            
            self.image_label.set_active(True)
            self.pulse_anim.stop()
            
            self.btn_encrypt.show()
            self.btn_save.hide()
            self.progress.hide()

    # --- CRYPTO LOGIC ---
    def start_encryption(self):
        if not self.selected_file_path:
            ModernMessageBox("Error", "Please select an image first.", self).exec()
            return
        password = self.input_key.text()
        algo = self.combo_algo.currentText()
        if "RSA" not in algo and not password:
            ModernMessageBox("Error", "Please enter a secret key.", self).exec()
            return
        self.progress.show()
        self.btn_encrypt.setEnabled(False)
        self.btn_encrypt.setText("Encrypting...")
        QTimer.singleShot(100, lambda: self.perform_crypto(algo, password))

    def perform_crypto(self, algo, password):
        try:
            with open(self.selected_file_path, "rb") as f:
                file_data = f.read()
            if "AES" in algo:
                key = hashlib.sha256(password.encode()).digest()
                cipher = AES.new(key, AES.MODE_CBC)
                padded_data = pad(file_data, AES.block_size)
                encrypted_bytes = cipher.encrypt(padded_data)
                self.encrypted_data = cipher.iv + encrypted_bytes
            elif "DES" in algo:
                key = hashlib.sha256(password.encode()).digest()[:8]
                cipher = DES.new(key, DES.MODE_CBC)
                padded_data = pad(file_data, DES.block_size)
                encrypted_bytes = cipher.encrypt(padded_data)
                self.encrypted_data = cipher.iv + encrypted_bytes
            elif "RSA" in algo:
                session_key = get_random_bytes(16)
                cipher_aes = AES.new(session_key, AES.MODE_CBC)
                padded_data = pad(file_data, AES.block_size)
                ciphertext = cipher_aes.encrypt(padded_data)
                key_pair = RSA.generate(2048)
                self.private_key_data = key_pair.export_key(
                  passphrase=password,
                  pkcs=8,
                  protection="scryptAndAES128-CBC"
                )
                public_key = key_pair.publickey()
                cipher_rsa = PKCS1_OAEP.new(public_key)
                enc_session_key = cipher_rsa.encrypt(session_key)
                self.encrypted_data = enc_session_key + cipher_aes.iv + ciphertext
            self.progress.setValue(100)
            self.encryption_finished()
        except Exception as e:
            self.progress.hide()
            self.btn_encrypt.setEnabled(True)
            self.btn_encrypt.setText("Encrypt Now")
            ModernMessageBox("Error", f"Encryption Failed:\n{str(e)}", self).exec()

    def encryption_finished(self):
        self.btn_encrypt.hide()
        self.btn_save.show()
        self.btn_encrypt.setEnabled(True)
        self.btn_encrypt.setText("Encrypt Now")
        msg = "Encryption complete!"
        if self.private_key_data:
            msg += "\n\nNote: You used RSA. Save your PRIVATE KEY!"
        ModernMessageBox("Success", msg, self).exec()

    def save_encrypted_file(self):
        if not self.encrypted_data: return
        original_ext = os.path.splitext(self.selected_file_path)[1]
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Encrypted File", "encrypted_image" + original_ext, "Encrypted Files (*.enc);;Original Format (*" + original_ext + ")")
        if save_path:
            try:
                with open(save_path, "wb") as f: f.write(self.encrypted_data)
                if self.private_key_data:
                    key_path, _ = QFileDialog.getSaveFileName(self, "Save PRIVATE KEY", "private_key.pem", "PEM Files (*.pem)")
                    if key_path:
                        with open(key_path, "wb") as f: f.write(self.private_key_data)
                ModernMessageBox("Saved", "File saved successfully!", self).exec()
                self.reset_ui()
            except Exception as e:
                ModernMessageBox("Error", f"Failed to save:\n{str(e)}", self).exec()

    def reset_ui(self):
        self.selected_file_path = None
        self.encrypted_data = None
        self.private_key_data = None
        self.image_label.clear()
        self.image_label.setText("No Image Selected")
        self.image_label.set_active(False)
        self.pulse_anim.start()
        self.input_key.clear()
        self.progress.setValue(0)
        self.progress.hide()
        self.btn_save.hide()
        self.btn_encrypt.show()