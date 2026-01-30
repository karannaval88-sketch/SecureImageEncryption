import os
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QFrame, QPushButton,
    QGraphicsOpacityEffect, QGraphicsDropShadowEffect
)
from PySide6.QtGui import (
    QColor, QPixmap, QCursor, QIcon, QPainter, QRadialGradient, QBrush
)
from PySide6.QtCore import (
    Qt, QPropertyAnimation, QParallelAnimationGroup, QSequentialAnimationGroup, 
    QEasingCurve, Signal, Property, QSize, QEvent, QPoint, QRect
)

# --- PATH CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(BASE_DIR, "assets", "icons")

# --- ANIMATION UTILS ---
def fade_in_lift(widget, delay=0, duration=500, lift_height=20):
    """
    Standard 'Cinematic Entry' animation for any widget.
    Fades opacity 0->1 and moves Y +20 -> 0.
    """
    # 1. Opacity Effect
    opacity_effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(opacity_effect)
    
    # Opacity Animation
    anim_opacity = QPropertyAnimation(opacity_effect, b"opacity")
    anim_opacity.setStartValue(0.0)
    anim_opacity.setEndValue(1.0)
    anim_opacity.setDuration(duration)
    anim_opacity.setEasingCurve(QEasingCurve.OutCubic)

    # Note: Moving widgets inside a Layout is complex. 
    # For simplicity/stability in PySide6 layouts, we stick to Opacity 
    # for the generic helper, but Cards implement their own Lift.
    
    group = QParallelAnimationGroup(widget)
    group.addAnimation(anim_opacity)
    
    if delay > 0:
        seq = QSequentialAnimationGroup(widget)
        seq.addPause(delay)
        seq.addAnimation(group)
        seq.start(QPropertyAnimation.DeleteWhenStopped)
    else:
        group.start(QPropertyAnimation.DeleteWhenStopped)

# --- 1. PREMIUM BUTTON (Action Feedback) ---
class PremiumButton(QPushButton):
    """
    A button that feels tactile.
    - Scales down slightly on press (1.0 -> 0.97)
    - Glows/Brightens on hover
    """
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(130, 40)
        
        # State styling
        self._base_style = """
            QPushButton { 
                background-color: transparent; 
                color: #ef4444; 
                border: 1px solid rgba(239, 68, 68, 0.3); 
                border-radius: 12px; 
                font-weight: 600;
                font-size: 14px;
            }
            QPushButton:hover { 
                background-color: rgba(239, 68, 68, 0.1); 
                border: 1px solid #dc2626;
            }
        """
        self.setStyleSheet(self._base_style)
        
        # Animation Properties
        self._scale_val = 1.0

    def get_scale(self): return self._scale_val
    def set_scale(self, val):
        self._scale_val = val
        # Simulate scale via style margin/padding hack or just keep it simple with border
        # Real scaling in Qt Widgets requires QTransform which fights with Layouts.
        # We will simulate "Press" by slightly increasing border width or darkening.
        # For this example, we'll use a visual color shift which is safer.
        pass 

    # Mouse Events for "Tactile" Feel
    def mousePressEvent(self, e):
        # "Compress" Effect visually
        self.setStyleSheet("""
            QPushButton { 
                background-color: rgba(239, 68, 68, 0.2); 
                color: #b91c1c; 
                border: 2px solid #b91c1c; /* Thicker border = "pressed" feel */
                border-radius: 12px; 
                font-weight: 600;
                font-size: 13px; /* Slightly smaller text = "recede" feel */
            }
        """)
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        # Spring back
        self.setStyleSheet(self._base_style)
        super().mouseReleaseEvent(e)

# --- 2. CACHED BACKGROUND ---
class CachedBackground(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._cache = None

    def paintEvent(self, event):
        painter = QPainter(self)
        if self._cache is None or self._cache.size() != self.size():
            self._cache = QPixmap(self.size())
            self._cache.fill(Qt.transparent)
            cache_painter = QPainter(self._cache)
            center = QPoint(self.width() * 0.5, self.height() * 0.6)
            radius = max(self.width(), self.height()) * 0.7
            radial = QRadialGradient(center, radius)
            radial.setColorAt(0.0, QColor("#132a45")) 
            radial.setColorAt(0.35, QColor("#0f1e33"))
            radial.setColorAt(0.65, QColor("#0a1426"))
            radial.setColorAt(1.0, QColor("#040812")) 
            cache_painter.fillRect(self.rect(), QBrush(radial))
            cache_painter.end()
        painter.drawPixmap(0, 0, self._cache)

# --- 3. OPTIMIZED HALO ---
class OptimizedHalo(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(800, 800)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._generate_halo()

    def _generate_halo(self):
        pixmap = QPixmap(800, 800)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        gradient = QRadialGradient(400, 400, 400)
        gradient.setColorAt(0.0, QColor(56, 189, 248, 60)) 
        gradient.setColorAt(0.4, QColor(56, 189, 248, 15))  
        gradient.setColorAt(1.0, Qt.transparent)
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, 800, 800)
        painter.end()
        self.setPixmap(pixmap)

# --- 4. PREMIUM HOVER CARD ---
class HoverCard(QFrame):
    clicked = Signal()

    def __init__(self, title, icon_name, description, parent=None):
        super().__init__(parent)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        
        self._card_width = 260
        self.default_width = 260
        self.expanded_width = 300
        self._lift_val = 0 
        
        self.setFixedHeight(360) 
        self.setFixedWidth(self.default_width)
        self.setStyleSheet("background: transparent; border: none;") 
        
        # We add a generic opacity effect for the Entry Animation
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(1.0) # Default visible

        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(0)
        self.layout.setContentsMargins(0, 40, 0, 0) 

        self.container = QFrame()
        self.container.setFixedHeight(320)
        self.container.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(50, 60, 80, 0.6), stop:1 rgba(20, 30, 50, 0.9));
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-top: 1px solid rgba(255, 255, 255, 0.2); 
                border-radius: 24px;
            }
        """)

        self.layout.addWidget(self.container)

        inner_layout = QVBoxLayout(self.container)
        inner_layout.setContentsMargins(20, 30, 20, 30)
        inner_layout.setSpacing(15)

        self.icon_frame = QLabel()
        self.icon_frame.setFixedSize(70, 70)
        self.icon_frame.setStyleSheet("""
            background-color: rgba(255, 255, 255, 0.05); 
            border-radius: 18px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        """)
        self.icon_frame.setAlignment(Qt.AlignCenter)
        
        icon_path = os.path.join(ICON_DIR, icon_name)
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path)
            self.icon_frame.setPixmap(pix.scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            
        inner_layout.addWidget(self.icon_frame, alignment=Qt.AlignHCenter)

        self.lbl_title = QLabel(title)
        self.lbl_title.setAlignment(Qt.AlignHCenter)
        self.lbl_title.setStyleSheet("color: white; font-size: 18px; font-weight: 700; background: transparent; border: none;")
        inner_layout.addWidget(self.lbl_title, alignment=Qt.AlignHCenter)
        
        self.lbl_desc = QLabel(description)
        self.lbl_desc.setAlignment(Qt.AlignHCenter)
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setStyleSheet("color: rgba(148, 163, 184, 0.7); font-size: 13px; background: transparent; border: none; line-height: 1.4;")
        inner_layout.addWidget(self.lbl_desc, alignment=Qt.AlignHCenter)
        inner_layout.addStretch()

    # Properties
    def get_card_width(self): return self._card_width
    def set_card_width(self, width):
        self._card_width = width
        self.setFixedWidth(width)
    cardWidth = Property(int, get_card_width, set_card_width)

    def get_lift(self): return self._lift_val
    def set_lift(self, val):
        self._lift_val = val
        self.layout.setContentsMargins(0, 40 - val, 0, val)
    cardLift = Property(int, get_lift, set_lift)

    def mousePressEvent(self, event):
        self.clicked.emit()
        super().mousePressEvent(event)
        
    # --- ANIMATION METHOD: FADE + SLIDE UP ---
    def animate_entry(self, delay=0):
        # Reset state
        self.opacity_effect.setOpacity(0)
        self.set_lift(-30) # Start lower than normal (40 + 30 = 70px margin)
        
        # Parallel group for Lift + Fade
        group = QParallelAnimationGroup(self)
        
        # Fade In
        anim_fade = QPropertyAnimation(self.opacity_effect, b"opacity")
        anim_fade.setStartValue(0)
        anim_fade.setEndValue(1)
        anim_fade.setDuration(600)
        anim_fade.setEasingCurve(QEasingCurve.OutCubic)
        
        # Lift Up (Return to 0 lift)
        anim_lift = QPropertyAnimation(self, b"cardLift")
        anim_lift.setStartValue(-30)
        anim_lift.setEndValue(0)
        anim_lift.setDuration(700) # Slightly slower than fade for "settling" feel
        anim_lift.setEasingCurve(QEasingCurve.OutQuart)
        
        group.addAnimation(anim_fade)
        group.addAnimation(anim_lift)
        
        # Add Delay
        seq = QSequentialAnimationGroup(self)
        seq.addPause(delay)
        seq.addAnimation(group)
        seq.start(QPropertyAnimation.DeleteWhenStopped)

# --- DASHBOARD WINDOW ---
class DashboardWindow(QWidget):
    logout_signal = Signal()
    encrypt_signal = Signal()
    decrypt_signal = Signal()
    transfer_signal = Signal()
    scan_signal = Signal() 

    def __init__(self):
        super().__init__()
        self.cards = []
        self.init_ui()

    def init_ui(self):
        self.setObjectName("dashboard_screen")
        self.setStyleSheet("background: transparent;") 
        
        # Background Layers
        self.bg_layer = CachedBackground(self)
        self.bg_layer.lower()
        
        self.reactive_halo = OptimizedHalo(self)
        self.reactive_halo.hide()
        
        self.halo_opacity = QGraphicsOpacityEffect(self.reactive_halo)
        self.reactive_halo.setGraphicsEffect(self.halo_opacity)
        self.halo_anim = QPropertyAnimation(self.halo_opacity, b"opacity")
        self.halo_anim.setDuration(400) 
        self.halo_anim.setEasingCurve(QEasingCurve.OutQuart)

        # Overlays
        self.top_light = QWidget(self)
        self.top_light.setStyleSheet("""
            background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1, stop: 0 rgba(25, 55, 95, 160), stop: 0.5 rgba(25, 55, 95, 60), stop: 1 rgba(25, 55, 95, 0));
        """)
        self.top_light.setAttribute(Qt.WA_TransparentForMouseEvents)
        
        self.vignette = QWidget(self)
        self.vignette.setStyleSheet("""
            background: qradialgradient(cx: 0.5, cy: 0.5, radius: 1.0, stop: 0 rgba(0,0,0,0), stop: 0.7 rgba(0,0,0,0), stop: 1 rgba(0,0,0,140));
        """)
        self.vignette.setAttribute(Qt.WA_TransparentForMouseEvents)

        # Main Layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(50, 30, 50, 60)
        main_layout.setSpacing(20)

        # Header
        header_layout = QHBoxLayout()
        welcome_text = QVBoxLayout()
        welcome_text.setSpacing(5)
        
        self.lbl_title = QLabel("Secure Dashboard")
        self.lbl_title.setStyleSheet("font-size: 32px; font-weight: 800; color: white; background: transparent;")
        self.lbl_sub = QLabel("Select an action to proceed")
        self.lbl_sub.setStyleSheet("font-size: 15px; color: #94a3b8; background: transparent;")
        
        welcome_text.addWidget(self.lbl_title)
        welcome_text.addWidget(self.lbl_sub)
        
        # Logout (PREMIUM BUTTON)
        self.btn_logout = PremiumButton(" Logout")
        
        logout_icon_path = os.path.join(ICON_DIR, "logout.png")
        if os.path.exists(logout_icon_path):
            pix = QPixmap(logout_icon_path)
            mask = pix.createMaskFromColor(Qt.transparent, Qt.MaskInColor)
            pix.fill(QColor("#ef4444")) 
            pix.setMask(mask)
            self.btn_logout.setIcon(QIcon(pix))
            self.btn_logout.setIconSize(QSize(16, 16))

        self.btn_logout.clicked.connect(self.logout_signal.emit)

        header_layout.addLayout(welcome_text)
        header_layout.addStretch()
        header_layout.addWidget(self.btn_logout)
        main_layout.addLayout(header_layout)
        
        main_layout.addStretch(1)

        # Cards Layout
        self.cards_layout = QHBoxLayout()
        self.cards_layout.setSpacing(20) 
        self.cards_layout.setAlignment(Qt.AlignCenter)

        self.card_encrypt = HoverCard("Encrypt File", "lock.png", "Secure your images with AES-256 military-grade encryption.")
        self.card_encrypt.clicked.connect(self.encrypt_signal.emit)
        
        self.card_decrypt = HoverCard("Decrypt File", "lock_unlock.png", "Unlock your secure files with your unique private key.")
        self.card_decrypt.clicked.connect(self.decrypt_signal.emit)
        
        self.card_transfer = HoverCard("Secure Share", "transfer.png", "Transfer files instantly to nearby devices over secure LAN.")
        self.card_transfer.clicked.connect(self.transfer_signal.emit)

        self.card_scan = HoverCard("AI Threat Scan", "ai_scan.png", "Analyze files for hidden malware using local AI heuristics.")
        self.card_scan.clicked.connect(self.scan_signal.emit)

        self.cards = [self.card_encrypt, self.card_decrypt, self.card_transfer, self.card_scan]

        for card in self.cards:
            self.cards_layout.addWidget(card)
            card.installEventFilter(self)

        main_layout.addLayout(self.cards_layout)
        main_layout.addStretch(1)

        # Z-ORDER
        self.bg_layer.lower()
        self.reactive_halo.raise_()
        self.top_light.raise_()
        self.vignette.raise_()

        # START ENTRY ANIMATION (Automated)
        self.run_entry_sequence()

    def run_entry_sequence(self):
        # 1. Animate Header Text (Fade In)
        fade_in_lift(self.lbl_title, delay=100)
        fade_in_lift(self.lbl_sub, delay=200)
        fade_in_lift(self.btn_logout, delay=300)

        # 2. Animate Cards (Staggered)
        delay_ms = 400
        for card in self.cards:
            card.animate_entry(delay=delay_ms)
            delay_ms += 100 # Add 100ms delay for each subsequent card

    def resizeEvent(self, event):
        self.bg_layer.setGeometry(0, 0, self.width(), self.height())
        self.top_light.setGeometry(0, 0, self.width(), 260)
        self.vignette.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(event)

    def eventFilter(self, watched, event):
        if watched in self.cards:
            if event.type() == QEvent.Type.Enter:
                self.animate_cards(focus_card=watched)
                self.show_reactive_background(watched)
            elif event.type() == QEvent.Type.Leave:
                self.reset_cards()
                self.hide_reactive_background()
        return super().eventFilter(watched, event)

    def show_reactive_background(self, card):
        self.reactive_halo.stackUnder(self.top_light) 
        card_center = card.mapTo(self, card.rect().center())
        halo_size = self.reactive_halo.size()
        self.reactive_halo.move(
            int(card_center.x() - halo_size.width() / 2),
            int(card_center.y() - halo_size.height() / 2)
        )
        self.reactive_halo.show()
        self.halo_anim.stop()
        self.halo_anim.setStartValue(self.halo_opacity.opacity())
        self.halo_anim.setEndValue(1.0)
        self.halo_anim.start()

    def hide_reactive_background(self):
        self.halo_anim.stop()
        self.halo_anim.setStartValue(self.halo_opacity.opacity())
        self.halo_anim.setEndValue(0.0)
        self.halo_anim.start()

    def animate_cards(self, focus_card):
        self.anim_group = QParallelAnimationGroup()
        for card in self.cards:
            anim_width = QPropertyAnimation(card, b"cardWidth")
            anim_width.setDuration(350)
            anim_width.setEasingCurve(QEasingCurve.OutQuart) 
            anim_lift = QPropertyAnimation(card, b"cardLift")
            anim_lift.setDuration(350)
            anim_lift.setEasingCurve(QEasingCurve.OutQuart)

            if card == focus_card:
                anim_width.setStartValue(card.width())
                anim_width.setEndValue(card.expanded_width)
                anim_lift.setStartValue(card.get_lift())
                anim_lift.setEndValue(30)
                # Active Style
                card.container.setStyleSheet("""
                    QFrame {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(56, 189, 248, 0.15), stop:1 rgba(15, 23, 42, 0.95));
                        border: 2px solid #38bdf8;
                        border-top: 2px solid #7dd3fc;
                        border-radius: 24px;
                    }
                """)
                card.icon_frame.setStyleSheet("""
                    background-color: rgba(56, 189, 248, 0.1); 
                    border-radius: 18px;
                    border: 1px solid rgba(56, 189, 248, 0.3);
                """)
                card.lbl_title.setStyleSheet("color: #38bdf8; font-size: 18px; font-weight: 700; background: transparent; border: none;")
            else:
                anim_width.setStartValue(card.width())
                anim_width.setEndValue(card.default_width)
                anim_lift.setStartValue(card.get_lift())
                anim_lift.setEndValue(0)
                # Inactive Style
                card.container.setStyleSheet("""
                    QFrame {
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(50, 60, 80, 0.6), stop:1 rgba(20, 30, 50, 0.9));
                        border: 1px solid rgba(255, 255, 255, 0.08);
                        border-top: 1px solid rgba(255, 255, 255, 0.2);
                        border-radius: 24px;
                    }
                """)
                card.icon_frame.setStyleSheet("""
                    background-color: rgba(255, 255, 255, 0.05); 
                    border-radius: 18px;
                    border: 1px solid rgba(255, 255, 255, 0.05);
                """)
                card.lbl_title.setStyleSheet("color: rgba(148, 163, 184, 0.5); font-size: 18px; font-weight: 700; background: transparent; border: none;")

            self.anim_group.addAnimation(anim_width)
            self.anim_group.addAnimation(anim_lift)
        self.anim_group.start()

    def reset_cards(self):
        self.anim_group = QParallelAnimationGroup()
        for card in self.cards:
            anim_width = QPropertyAnimation(card, b"cardWidth")
            anim_width.setDuration(400)
            anim_width.setEasingCurve(QEasingCurve.OutQuart)
            anim_width.setStartValue(card.width())
            anim_width.setEndValue(card.default_width)
            anim_lift = QPropertyAnimation(card, b"cardLift")
            anim_lift.setDuration(400)
            anim_lift.setEasingCurve(QEasingCurve.OutQuart)
            anim_lift.setStartValue(card.get_lift())
            anim_lift.setEndValue(0)
            card.container.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(50, 60, 80, 0.6), stop:1 rgba(20, 30, 50, 0.9));
                    border: 1px solid rgba(255, 255, 255, 0.08);
                    border-top: 1px solid rgba(255, 255, 255, 0.2);
                    border-radius: 24px;
                }
            """)
            card.icon_frame.setStyleSheet("""
                background-color: rgba(255, 255, 255, 0.05); 
                border-radius: 18px;
                border: 1px solid rgba(255, 255, 255, 0.05);
            """)
            card.lbl_title.setStyleSheet("color: white; font-size: 18px; font-weight: 700; background: transparent; border: none;")
            self.anim_group.addAnimation(anim_width)
            self.anim_group.addAnimation(anim_lift)
        self.anim_group.start()