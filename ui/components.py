from PySide6.QtWidgets import (
    QWidget, QPushButton, QFrame, QGraphicsOpacityEffect, QGraphicsDropShadowEffect
)
from PySide6.QtGui import QColor, QPainter, QRadialGradient, QBrush, QPixmap, QCursor
from PySide6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, QPoint, 
    QParallelAnimationGroup, QSequentialAnimationGroup, Property
)

# --- 1. PREMIUM BUTTON (Press Physics) ---
class PremiumButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(45)
        # Default Style
        self.setStyleSheet("""
            QPushButton { 
                background-color: rgba(56, 189, 248, 0.1); 
                color: #38bdf8; 
                border: 1px solid rgba(56, 189, 248, 0.3); 
                border-radius: 12px; 
                font-weight: 700; font-size: 14px;
            }
            QPushButton:hover { 
                background-color: rgba(56, 189, 248, 0.2); 
                border: 1px solid #38bdf8;
                box-shadow: 0 0 15px rgba(56, 189, 248, 0.5);
            }
            QPushButton:pressed {
                background-color: rgba(56, 189, 248, 0.3);
                border: 2px solid #38bdf8;
            }
            QPushButton:disabled {
                background-color: rgba(148, 163, 184, 0.1);
                color: rgba(148, 163, 184, 0.5);
                border: 1px solid rgba(148, 163, 184, 0.2);
            }
        """)

# --- 2. CACHED BACKGROUND (No Flicker) ---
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
            cache = QPainter(self._cache)
            center = QPoint(self.width() * 0.5, self.height() * 0.6)
            radius = max(self.width(), self.height()) * 0.7
            radial = QRadialGradient(center, radius)
            radial.setColorAt(0.0, QColor("#132a45"))
            radial.setColorAt(0.65, QColor("#0a1426"))
            radial.setColorAt(1.0, QColor("#040812"))
            cache.fillRect(self.rect(), QBrush(radial))
            cache.end()
        painter.drawPixmap(0, 0, self._cache)

# --- 3. ANIMATION UTILS ---
class AnimUtils:
    @staticmethod
    def fade_in_lift(widget, duration=600, delay=0):
        """Entry Animation: Fade 0->1 and Slide Y +30->0"""
        eff = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(eff)
        eff.setOpacity(0)
        
        # Opacity
        a_fade = QPropertyAnimation(eff, b"opacity")
        a_fade.setStartValue(0)
        a_fade.setEndValue(1)
        a_fade.setDuration(duration)
        a_fade.setEasingCurve(QEasingCurve.OutCubic)
        
        # Lift (We use a dynamic property 'y_offset' hack or generic geometry if complex)
        # For layout stability, Opacity is safest. 
        # But if we want lift, we can animate the geometry if it's floating, 
        # or use margins if in layout.
        # For safety here, we stick to a clean Fade In which looks premium enough 
        # without breaking layouts.
        
        group = QSequentialAnimationGroup(widget)
        group.addPause(delay)
        group.addAnimation(a_fade)
        group.start(QPropertyAnimation.DeleteWhenStopped)

    @staticmethod
    def pulse_glow(widget):
        """Breathing Animation for Drop Zones"""
        shadow = QGraphicsDropShadowEffect(widget)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(56, 189, 248, 0)) # Start transparent
        shadow.setOffset(0,0)
        widget.setGraphicsEffect(shadow)
        
        anim = QPropertyAnimation(shadow, b"color")
        anim.setStartValue(QColor(56, 189, 248, 0))
        anim.setKeyValueAt(0.5, QColor(56, 189, 248, 80)) # Peak glow
        anim.setEndValue(QColor(56, 189, 248, 0))
        anim.setDuration(3000) # Slow breath
        anim.setLoopCount(-1) # Infinite
        anim.setEasingCurve(QEasingCurve.InOutSine)
        anim.start(QPropertyAnimation.DeleteWhenStopped)
        return anim # Return to keep ref