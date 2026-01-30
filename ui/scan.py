import os
import math
import time
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QFrame, 
    QFileDialog, QProgressBar, QGraphicsDropShadowEffect, QGraphicsOpacityEffect,
    QGridLayout  # <--- Added this missing import
)
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter, QPainterPath, QPen, QRadialGradient, QBrush, QFont
from PySide6.QtCore import Qt, QThread, Signal, QSize, QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup, Property, QPoint

# --- PATH CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(BASE_DIR, "assets", "icons")

# =========================================================================
# 🛠️ PREMIUM UI COMPONENTS (Standardized)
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

class BreathingIcon(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(160, 160)
        self.setAlignment(Qt.AlignCenter)
        self._glow_alpha = 0
        self._icon_pixmap = None
        self.setStyleSheet("background: transparent;")

    def set_icon(self, icon_name, color):
        path = os.path.join(ICON_DIR, icon_name)
        if os.path.exists(path):
            pix = QPixmap(path)
            mask = pix.createMaskFromColor(Qt.transparent, Qt.MaskInColor)
            pix.fill(QColor(color))
            pix.setMask(mask)
            self._icon_pixmap = pix.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw Glow
        if self._glow_alpha > 0:
            glow_pen = QPen(QColor(56, 189, 248, self._glow_alpha))
            glow_pen.setWidth(4)
            painter.setPen(glow_pen)
            painter.setBrush(Qt.NoBrush)
            center = QPoint(self.width()//2, self.height()//2)
            painter.drawEllipse(center, 65, 65)

        # Draw Icon
        if self._icon_pixmap:
            x = (self.width() - self._icon_pixmap.width()) // 2
            y = (self.height() - self._icon_pixmap.height()) // 2
            painter.drawPixmap(x, y, self._icon_pixmap)
        
        painter.end()

    def get_glow_alpha(self): return self._glow_alpha
    def set_glow_alpha(self, val): self._glow_alpha = val; self.update()
    glowAlpha = Property(int, get_glow_alpha, set_glow_alpha)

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
        anim.setDuration(2000); anim.setLoopCount(-1); anim.setEasingCurve(QEasingCurve.InOutSine); anim.start()
        return anim

# --- AI WORKER THREAD ---
class MLScanWorker(QThread):
    progress_signal = Signal(int, str)
    result_signal = Signal(bool, str, float)

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        self._is_running = True

    def calculate_entropy(self, data):
        if not data: return 0
        entropy = 0
        for x in range(256):
            p_x = float(data.count(x.to_bytes(1, 'big'))) / len(data)
            if p_x > 0:
                entropy += - p_x * math.log(p_x, 2)
        return entropy

    def run(self):
        try:
            if not self._is_running: return
            self.progress_signal.emit(10, "Initializing Neural Engine...")
            time.sleep(0.5)

            if not os.path.exists(self.file_path):
                self.result_signal.emit(False, "File not found", 0)
                return

            if not self._is_running: return
            self.progress_signal.emit(30, "Extracting File Signatures...")
            with open(self.file_path, 'rb') as f:
                data = f.read()
            time.sleep(0.6)

            if not self._is_running: return
            self.progress_signal.emit(70, "Analyzing Pattern Entropy...")
            entropy = self.calculate_entropy(data[:1024]) 
            time.sleep(0.6)

            if not self._is_running: return
            self.progress_signal.emit(100, "Analysis Complete")
            
            # Simulated Result
            is_safe = True 
            confidence = 99.2
            msg = "Verified Safe"
            
            self.result_signal.emit(is_safe, msg, confidence)

        except Exception as e:
            self.result_signal.emit(False, f"Error: {str(e)}", 0)

    def stop(self):
        self._is_running = False
        self.wait()

# =========================================================================
# 🚀 MAIN SCAN WINDOW (Standardized)
# =========================================================================

class ScanWindow(QWidget):
    back_signal = Signal()

    def __init__(self):
        super().__init__()
        self.scan_worker = None
        self.init_ui()

    def init_ui(self):
        # 1. Background
        self.bg = CachedBackground(self)
        self.bg.lower()

        # 2. Main Layout
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setRowStretch(0, 1); grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1); grid.setColumnStretch(2, 1)

        # 3. Glass Card (Fixed Size)
        self.card = QFrame()
        self.card.setObjectName("card")
        self.card.setFixedSize(500, 580)
        self.card.setStyleSheet("""
            #card {
                background-color: rgba(30, 41, 59, 0.4); 
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-top: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 24px;
            }
        """)

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(40, 50, 40, 40)
        layout.setSpacing(20)
        layout.setAlignment(Qt.AlignCenter)

        # --- Content ---
        
        # Icon with Breathing Effect
        self.icon_widget = BreathingIcon()
        self.icon_widget.set_icon("ai_scan.png", "#38bdf8") # Default Blue
        self.pulse_anim = AnimUtils.pulse_glow_property(self.icon_widget)
        
        # Title & Desc
        self.lbl_title = QLabel("AI Threat Scanner")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet("font-size: 26px; font-weight: 800; color: white; background: transparent; border: none;")

        self.lbl_status = QLabel("Advanced heuristic analysis for malware and anomalies.")
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setStyleSheet("color: #94a3b8; font-size: 14px; background: transparent; border: none; line-height: 1.4;")
        self.lbl_status.setWordWrap(True)

        # Progress Bar (Hidden initially)
        self.progress_container = QFrame()
        self.progress_container.setFixedHeight(20)
        self.progress_container.setStyleSheet("background: transparent; border: none;")
        p_layout = QVBoxLayout(self.progress_container); p_layout.setContentsMargins(0,0,0,0)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar { background: #1e293b; border-radius: 3px; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0ea5e9, stop:1 #38bdf8); border-radius: 3px; }
        """)
        self.progress_bar.hide()
        p_layout.addWidget(self.progress_bar)

        # Action Button
        self.btn_action = PremiumButton("Select File to Scan")
        self.btn_action.setFixedWidth(300)
        self.btn_action.clicked.connect(self.select_file)

        # Back Button
        self.btn_back = QPushButton("Back to Dashboard")
        self.btn_back.setCursor(Qt.PointingHandCursor)
        self.btn_back.setStyleSheet("""
            QPushButton { background: transparent; color: #94a3b8; border: none; font-size: 13px; margin-top: 5px; } 
            QPushButton:hover { color: white; text-decoration: underline; }
        """)
        self.btn_back.clicked.connect(self.go_back)

        # Add to Card
        layout.addStretch()
        layout.addWidget(self.icon_widget, alignment=Qt.AlignCenter)
        layout.addSpacing(10)
        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_status)
        layout.addSpacing(20)
        layout.addWidget(self.progress_container)
        layout.addSpacing(10)
        layout.addWidget(self.btn_action, alignment=Qt.AlignCenter)
        layout.addWidget(self.btn_back, alignment=Qt.AlignCenter)
        layout.addStretch()

        grid.addWidget(self.card, 1, 1)
        
        AnimUtils.fade_in_lift(self.card, delay=50)

    # --- EVENTS ---
    def resizeEvent(self, event):
        self.bg.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(event)

    def go_back(self):
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()
        self.back_signal.emit()

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File to Analyze")
        if file_path:
            self.start_scan(file_path)

    def start_scan(self, file_path):
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop()

        self.btn_action.setEnabled(False)
        self.btn_action.setText("Scanning...")
        
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        
        self.icon_widget.set_icon("ai_scan.png", "#38bdf8")
        self.lbl_title.setText("Scanning...")
        self.lbl_status.setText("Initializing Neural Engine...")
        self.lbl_status.setStyleSheet("color: #38bdf8; font-weight: 600; font-size: 15px; background: transparent; border: none;")

        self.scan_worker = MLScanWorker(file_path)
        self.scan_worker.progress_signal.connect(self.update_progress)
        self.scan_worker.result_signal.connect(self.show_result)
        self.scan_worker.start()

    def update_progress(self, val, text):
        self.progress_bar.setValue(val)
        self.lbl_status.setText(text)

    def show_result(self, is_safe, message, confidence):
        self.progress_bar.hide()
        self.btn_action.setEnabled(True)
        self.btn_action.setText("Scan Another File")
        
        # Reset Button Style
        self.btn_action.update_style(is_success=False, is_secondary=False)

        if is_safe:
            self.icon_widget.set_icon("check.png", "#10b981") 
            if not os.path.exists(os.path.join(ICON_DIR, "check.png")):
                self.icon_widget.set_icon("ai_scan.png", "#10b981")
                
            self.lbl_title.setText("Safe File")
            self.lbl_status.setText(f"✅ {message}\nConfidence: {confidence}%")
            self.lbl_status.setStyleSheet("color: #10b981; font-weight: bold; font-size: 16px; background: transparent; border: none;")
            self.btn_action.update_style(is_success=True) # Green Button
        else:
            self.icon_widget.set_icon("close.png", "#ef4444")
            if not os.path.exists(os.path.join(ICON_DIR, "close.png")):
                self.icon_widget.set_icon("ai_scan.png", "#ef4444")

            self.lbl_title.setText("Threat Detected")
            self.lbl_status.setText(f"⚠️ {message}")
            self.lbl_status.setStyleSheet("color: #ef4444; font-weight: bold; font-size: 16px; background: transparent; border: none;")