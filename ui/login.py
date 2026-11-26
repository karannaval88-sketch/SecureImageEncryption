import os
import cv2
import time
import hashlib
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QFrame, 
    QLineEdit, QGraphicsDropShadowEffect, QCheckBox, QHBoxLayout, QToolButton,
    QGraphicsOpacityEffect
)
from PySide6.QtGui import QFont, QColor, QIcon, QPixmap, QImage, QPainter, QRadialGradient, QBrush, QPen
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QPoint, QThread, QSize, Property, QEasingCurve, QSequentialAnimationGroup

# --- PATH CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(BASE_DIR, "assets", "icons")

# Smart User File Finder
POSSIBLE_PATHS = [
    os.path.join(BASE_DIR, "users", "users.txt"),
    os.path.join(BASE_DIR, "users.txt")
]
USERS_FILE = None
for path in POSSIBLE_PATHS:
    if os.path.exists(path):
        USERS_FILE = path
        break

# --- PASSWORD HASH ---
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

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

class NeonGlowCard(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setGraphicsEffect(None) # Disable standard shadow
        self._glow_color = QColor("#38bdf8") # Default Cyan/Blue
        self.setStyleSheet("""
            NeonGlowCard {
                background-color: rgba(30, 41, 59, 0.6); 
                border-radius: 24px;
            }
        """)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(2, 2, -2, -2)
        
        # Draw Neon Glow/Border
        if self._glow_color.isValid():
            glow_pen = QPen(self._glow_color)
            glow_pen.setWidth(2)
            painter.setPen(glow_pen)
            painter.drawRoundedRect(rect, 24, 24)
            
            # Soft outer glow
            glow_pen.setWidth(4)
            glow_color_soft = QColor(self._glow_color)
            glow_color_soft.setAlpha(100)
            glow_pen.setColor(glow_color_soft)
            painter.setPen(glow_pen)
            painter.drawRoundedRect(rect.adjusted(-2,-2,2,2), 26, 26)

        super().paintEvent(event)

    def get_glow_color(self): return self._glow_color
    def set_glow_color(self, color): self._glow_color = QColor(color); self.update()
    glowColor = Property(QColor, get_glow_color, set_glow_color)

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
    def pulse_neon_glow(widget, start_color="#38bdf8", end_color="#0ea5e9"):
        anim = QPropertyAnimation(widget, b"glowColor")
        anim.setStartValue(QColor(start_color))
        anim.setKeyValueAt(0.5, QColor(end_color))
        anim.setEndValue(QColor(start_color))
        anim.setDuration(3000)
        anim.setLoopCount(-1)
        anim.setEasingCurve(QEasingCurve.InOutSine)
        anim.start()
        return anim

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


# --- FACE AUTHENTICATION WORKER ---
class FaceAuthWorker(QThread):

    frame_captured = Signal(QImage)
    auth_success = Signal()
    auth_failed = Signal(str)

    def __init__(self):
        super().__init__()
        self.running = True

    def run(self):
        cap = None

        try:
            # Try the default webcam first
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

            # Try another camera if camera 0 is unavailable
            if not cap.isOpened():
                cap.release()
                cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)

            if not cap.isOpened():
                self.auth_failed.emit(
                    "Camera not detected. Check your webcam connection and permissions."
                )
                return

            # Configure camera
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            # Load face detection model
            face_cascade_path = os.path.join(
                cv2.data.haarcascades,
                "haarcascade_frontalface_default.xml"
            )

            face_cascade = cv2.CascadeClassifier(face_cascade_path)

            if face_cascade.empty():
                self.auth_failed.emit(
                    "Face detection model could not be loaded."
                )
                return

            consecutive_frames = 0
            required_frames = 20

            start_time = time.time()
            timeout = 30

            while self.running:

                ret, frame = cap.read()

                if not ret or frame is None:
                    self.auth_failed.emit(
                        "Unable to read camera frames."
                    )
                    return

                frame = cv2.flip(frame, 1)

                gray = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2GRAY
                )

                faces = face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=4,
                    minSize=(40, 40)
                )

                if len(faces) > 0:

                    consecutive_frames += 1

                    for (x, y, w, h) in faces:
                        cv2.rectangle(
                            frame,
                            (x, y),
                            (x + w, y + h),
                            (0, 255, 0),
                            2
                        )

                else:
                    consecutive_frames = 0

                # Convert frame to Qt image
                rgb_image = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                h, w, ch = rgb_image.shape

                qt_image = QImage(
                    rgb_image.data,
                    w,
                    h,
                    ch * w,
                    QImage.Format_RGB888
                ).copy()

                self.frame_captured.emit(qt_image)

                # Successful face detection
                if consecutive_frames >= required_frames:

                    self.auth_success.emit()
                    return

                # Timeout protection
                if time.time() - start_time > timeout:

                    self.auth_failed.emit(
                        "No face detected. Please try again with your face visible."
                    )
                    return

                time.sleep(0.03)

        except Exception as e:

            self.auth_failed.emit(
                f"Face verification error: {str(e)}"
            )

        finally:

            if cap is not None:
                cap.release()

    def stop(self):
        self.running = False
        self.wait(3000)

# --- HELPER: ICON COLORING ---
def get_colored_icon(filename, color_hex):
    path = os.path.join(ICON_DIR, filename)
    if not os.path.exists(path): return QIcon()
    pixmap = QPixmap(path)
    mask = pixmap.createMaskFromColor(Qt.transparent, Qt.MaskInColor)
    pixmap.fill(QColor(color_hex))
    pixmap.setMask(mask)
    return QIcon(pixmap)

# --- LOGIN WINDOW ---
class LoginWindow(QWidget):
    login_success = Signal()

    def __init__(self):
        super().__init__()
        self.face_worker = None
        self.password_shown = False
        self.is_face_verified = False 
        self.init_ui()

    def init_ui(self):
        # 1. SETUP BACKGROUND
        self.bg = CachedBackground(self)
        self.bg.lower()

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        # Login Card (Neon Glow)
        self.card = NeonGlowCard()
        self.card.setFixedSize(420, 480) 
        
        # Start Blue Pulse
        self.glow_anim = AnimUtils.pulse_neon_glow(self.card, "#38bdf8", "#0ea5e9")
        
        # Card Layout
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(40, 40, 40, 40)
        card_layout.setSpacing(15)

        # 1. Top Icon (Original Color)
        self.lbl_icon = QLabel()
        self.lbl_icon.setAlignment(Qt.AlignCenter)
        self.lbl_icon.setStyleSheet("background: transparent;")
        icon_path = os.path.join(ICON_DIR, "hacker.png")
        if not os.path.exists(icon_path): icon_path = os.path.join(ICON_DIR, "lock_login.png")
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path)
            self.lbl_icon.setPixmap(pix.scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        # 2. Title
        self.title = QLabel("Secure Login")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        self.title.setStyleSheet("color: white; border: none; background: transparent;")

        # 3. Camera (Hidden)
        self.lbl_camera = QLabel()
        self.lbl_camera.setFixedSize(310, 230)
        self.lbl_camera.setStyleSheet("background: #020617; border-radius: 12px; border: 2px solid #38bdf8;")
        self.lbl_camera.setAlignment(Qt.AlignCenter)
        self.lbl_camera.hide()
        
        self.lbl_cam_status = QLabel("Scanning...")
        self.lbl_cam_status.setAlignment(Qt.AlignCenter)
        self.lbl_cam_status.setStyleSheet("color: #38bdf8; font-weight: 600; margin-top: 5px; font-size: 13px; background: transparent; border: none;")
        self.lbl_cam_status.hide()

        # 4. CUSTOM INPUTS (Glassy)
        self.user_frame, self.user_input, _ = self.create_custom_input("user.png", "Username", is_password=False)
        self.pass_frame, self.pass_input, self.btn_eye = self.create_custom_input("lock_login.png", "Password", is_password=True)

        # 5. Checkbox
        self.chk_face = QCheckBox(" Verify Identity (Face ID)")
        self.chk_face.setCursor(Qt.PointingHandCursor)
        self.set_checkbox_icon("#94a3b8", size=26)
        
        self.chk_face.setStyleSheet("""
            QCheckBox { color: #94a3b8; font-size: 14px; spacing: 10px; background: transparent; border: none; }
            QCheckBox::indicator { width: 20px; height: 20px; border: 2px solid #334155; border-radius: 6px; background: transparent; }
            QCheckBox::indicator:checked { background: #0ea5e9; border-color: #0ea5e9; }
        """)
        self.chk_face.clicked.connect(self.handle_checkbox_click)

        # 6. Login Button (Premium)
        self.btn_login = PremiumButton("Login")
        self.btn_login.clicked.connect(self.final_login_check)
        
        # --- ASSEMBLY ---
        card_layout.addStretch()
        card_layout.addWidget(self.lbl_icon, alignment=Qt.AlignCenter)
        card_layout.addWidget(self.title)
        
        card_layout.addWidget(self.lbl_camera, alignment=Qt.AlignCenter)
        card_layout.addWidget(self.lbl_cam_status)
        
        # Inputs added as Frames
        card_layout.addSpacing(10)
        card_layout.addWidget(self.user_frame)
        card_layout.addWidget(self.pass_frame)
        
        card_layout.addSpacing(5)
        card_layout.addWidget(self.chk_face, alignment=Qt.AlignCenter)
        
        card_layout.addSpacing(10)
        card_layout.addWidget(self.btn_login)
        card_layout.addStretch()

        layout.addWidget(self.card)
        AnimUtils.fade_in_lift(self.card, delay=100)

    def resizeEvent(self, event):
        self.bg.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(event)

    def create_custom_input(self, icon_name, placeholder, is_password):
        frame = QFrame()
        frame.setFixedHeight(50)
        frame.setStyleSheet("""
            QFrame { 
                background: rgba(255, 255, 255, 0.05); 
                border: 1px solid rgba(255, 255, 255, 0.1); 
                border-radius: 12px; 
            }
        """)
        
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(15, 5, 10, 5) 
        layout.setSpacing(10) 
        
        # Icon Label
        lbl_icon = QLabel()
        lbl_icon.setFixedSize(20, 20)
        lbl_icon.setStyleSheet("background: transparent; border: none;")
        lbl_icon.setScaledContents(True)
        icon_path = os.path.join(ICON_DIR, icon_name)
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path)
            mask = pix.createMaskFromColor(Qt.transparent, Qt.MaskInColor)
            pix.fill(QColor("#cbd5e1"))
            pix.setMask(mask)
            lbl_icon.setPixmap(pix)
        layout.addWidget(lbl_icon)
        
        # Line Edit
        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setStyleSheet("background: transparent; border: none; color: white; font-size: 14px;")
        layout.addWidget(line_edit)
        
        btn_eye = None
        if is_password:
            line_edit.setEchoMode(QLineEdit.Password)
            btn_eye = QToolButton()
            btn_eye.setCursor(Qt.PointingHandCursor)
            btn_eye.setStyleSheet("background: transparent; border: none;")
            btn_eye.setIcon(get_colored_icon("eye.png", "#cbd5e1"))
            btn_eye.clicked.connect(self.toggle_password)
            layout.addWidget(btn_eye)
            
        return frame, line_edit, btn_eye

    def set_checkbox_icon(self, color, size=26):
        icon = get_colored_icon("scan-face.png", color)
        if not icon.isNull():
            self.chk_face.setIcon(icon)
            self.chk_face.setIconSize(QSize(size, size))

    def showEvent(self, event):
        super().showEvent(event)
        self.reset_form()

    def closeEvent(self, event):
        if self.face_worker and self.face_worker.isRunning():
            self.face_worker.stop()
        event.accept()

    def reset_form(self):
        self.stop_camera_view()
        self.user_input.clear()
        self.pass_input.clear()
        self.is_face_verified = False
        self.chk_face.setChecked(False)
        self.chk_face.setText(" Verify Identity (Face ID)")
        self.set_checkbox_icon("#94a3b8", size=26)
        self.chk_face.setStyleSheet("""
            QCheckBox { color: #94a3b8; font-size: 14px; spacing: 10px; background: transparent; border: none; }
            QCheckBox::indicator { width: 20px; height: 20px; border: 2px solid #334155; border-radius: 6px; background: transparent; }
            QCheckBox::indicator:checked { background: #0ea5e9; border-color: #0ea5e9; }
        """)
        # Reset Glow to Blue
        self.glow_anim.stop()
        self.glow_anim = AnimUtils.pulse_neon_glow(self.card, "#38bdf8", "#0ea5e9")
        self.btn_login.update_style(is_success=False)

    def handle_checkbox_click(self):
        if self.chk_face.isChecked():
            self.chk_face.setChecked(False) 
            self.start_face_auth()
        else:
            self.is_face_verified = False
            self.reset_form()

    def start_face_auth(self):
        self.user_frame.hide()
        self.pass_frame.hide()
        self.chk_face.hide()
        self.btn_login.hide()
        self.lbl_camera.show()
        self.lbl_cam_status.show()
        self.title.setText("Scanning...")
        
        self.face_worker = FaceAuthWorker()
        self.face_worker.frame_captured.connect(self.update_camera_frame)
        self.face_worker.auth_success.connect(self.on_verification_success)
        self.face_worker.auth_failed.connect(self.on_verification_failed)
        self.face_worker.start()

    def update_camera_frame(self, image):
        self.lbl_camera.setPixmap(QPixmap.fromImage(image).scaled(
            self.lbl_camera.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        ))

    
    def on_verification_failed(self, message):
        # Print the actual cause in the VS Code terminal for debugging.
        print("FACE VERIFICATION ERROR:", repr(message))

        self.is_face_verified = False

        # Stop the camera and restore the login interface.
        self.stop_camera_view()

        self.chk_face.setChecked(False)
        self.chk_face.setText(" Verify Identity (Face ID)")
        self.set_checkbox_icon("#ef4444", size=26)
        self.title.setText("Face Verification Failed")

        # Use an explicitly styled dialog so its message and button
        # remain readable with the application's dark theme.
        from PySide6.QtWidgets import QMessageBox

        msg = QMessageBox(self)
        msg.setWindowTitle("Face Verification Error")
        msg.setIcon(QMessageBox.Warning)
        msg.setText(str(message))
        msg.setStandardButtons(QMessageBox.Ok)
        msg.setStyleSheet("""
            QMessageBox {
                background-color: #192b40;
                color: white;
            }

            QMessageBox QLabel {
                color: white;
                font-size: 14px;
                min-width: 300px;
            }

            QMessageBox QPushButton {
                background-color: #11a9bd;
                color: white;
                border: none;
                padding: 8px 25px;
                border-radius: 5px;
                min-width: 70px;
            }

            QMessageBox QPushButton:hover {
                background-color: #0d899a;
            }
        """)
        msg.exec()

    def on_verification_success(self):
        self.is_face_verified = True
        self.stop_camera_view()
        self.chk_face.setChecked(True)
        self.chk_face.setText(" Identity Verified")
        
        # Change Glow to Green
        self.glow_anim.stop()
        self.card.set_glow_color("#10b981")
        
        self.set_checkbox_icon("#10b981", size=26) 
        self.chk_face.setStyleSheet("""
            QCheckBox { color: #10b981; font-weight: bold; font-size: 14px; spacing: 10px; background: transparent; border: none; }
            QCheckBox::indicator { width: 20px; height: 20px; border: 2px solid #10b981; border-radius: 6px; background: rgba(16, 185, 129, 0.2); }
            QCheckBox::indicator:checked { background: #10b981; border-color: #10b981; image: url(assets/icons/check.png); }
        """)
        self.btn_login.update_style(is_success=True)

    def stop_camera_view(self):
        if self.face_worker: self.face_worker.stop()
        self.lbl_camera.hide()
        self.lbl_cam_status.hide()
        self.title.setText("Secure Login")
        self.user_frame.show()
        self.pass_frame.show()
        self.chk_face.show()
        self.btn_login.show()

    def check_credentials_from_file(self, username, password):
        if not USERS_FILE: return username == "admin" and password == "admin"
        hashed = hash_password(password)
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip(): continue
                    parts = line.strip().split(",", 1)
                    if len(parts) >= 2:
                        u, p = parts[0].strip(), parts[1].strip()
                        if u == username and p == hashed:
                            return True
        except Exception as e:
           print("FaceAuthWorker error:", e)

        return False

    def final_login_check(self):
        u = self.user_input.text().strip()
        p = self.pass_input.text().strip()
        
        if not self.is_face_verified:
            # Error: Change glow to red
            self.glow_anim.stop()
            self.card.set_glow_color("#ef4444")
            
            self.shake_window()
            self.set_checkbox_icon("#ef4444", size=26)
            self.chk_face.setStyleSheet("""
                QCheckBox { color: #ef4444; font-weight: bold; font-size: 14px; spacing: 10px; background: transparent; border: none; }
                QCheckBox::indicator { width: 20px; height: 20px; border: 2px solid #ef4444; border-radius: 6px; background: transparent; }
            """)
            self.title.setText("Verify Identity First")
            return

        if self.check_credentials_from_file(u, p):
            self.login_success.emit()
        else:
            # Error: Change glow to red
            self.glow_anim.stop()
            self.card.set_glow_color("#ef4444")
            self.shake_window()
            self.user_input.setPlaceholderText("Invalid Credentials")

    def toggle_password(self):
        if self.password_shown:
            self.pass_input.setEchoMode(QLineEdit.Password)
            self.btn_eye.setIcon(get_colored_icon("eye.png", "#cbd5e1"))
            self.password_shown = False
        else:
            self.pass_input.setEchoMode(QLineEdit.Normal)
            self.btn_eye.setIcon(get_colored_icon("eye-off.png", "#cbd5e1"))
            self.password_shown = True

    def shake_window(self):
        anim = QPropertyAnimation(self.card, b"pos")
        anim.setDuration(100)
        anim.setLoopCount(3)
        start_pos = self.card.pos()
        anim.setKeyValueAt(0, start_pos)
        anim.setKeyValueAt(0.25, start_pos + QPoint(5, 0))
        anim.setKeyValueAt(0.75, start_pos + QPoint(-5, 0))
        anim.setKeyValueAt(1, start_pos)
        anim.start()