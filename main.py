import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget, QVBoxLayout # type: ignore
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, QParallelAnimationGroup # type: ignore

# Import all screens
from ui.login import LoginWindow
from ui.dashboard import DashboardWindow
from ui.transfer import TransferWindow
from ui.scan import ScanWindow 

# Dummy placeholders if you haven't created these files yet
try:
    from ui.encrypt import EncryptWindow
    from ui.decrypt import DecryptWindow
except ImportError:
    class EncryptWindow(QWidget): 
        back_signal = None 
    class DecryptWindow(QWidget): 
        back_signal = None

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Secure Image Encryption")
        
        # Main Container
        self.container = QWidget()
        self.container.setStyleSheet("""
            QWidget {
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 #020617,
                    stop:1 #0b1220
                );
            }
        """)
        self.setCentralWidget(self.container)

        # Stacked Widget
        self.stack = QStackedWidget(self.container)
        self.stack.setStyleSheet("background: transparent;")
        
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        # Initialize Screens
        self.login_screen = LoginWindow()
        self.dashboard_screen = DashboardWindow()
        self.encrypt_screen = EncryptWindow()
        self.decrypt_screen = DecryptWindow()
        self.transfer_screen = TransferWindow()
        self.scan_screen = ScanWindow() 

        # Add Screens to Stack
        self.stack.addWidget(self.login_screen)         # Index 0
        self.stack.addWidget(self.dashboard_screen)     # Index 1
        self.stack.addWidget(self.encrypt_screen)       # Index 2
        self.stack.addWidget(self.decrypt_screen)       # Index 3
        self.stack.addWidget(self.transfer_screen)      # Index 4
        self.stack.addWidget(self.scan_screen)          # Index 5 

        # --- CONNECT SIGNALS ---
        
        # Login -> Dashboard
        self.login_screen.login_success.connect(self.goto_dashboard)
        
        # Dashboard -> Logout
        self.dashboard_screen.logout_signal.connect(self.goto_login)
        
        # Dashboard -> Encrypt
        self.dashboard_screen.encrypt_signal.connect(self.goto_encrypt)
        if hasattr(self.encrypt_screen, 'back_signal') and self.encrypt_screen.back_signal:
            self.encrypt_screen.back_signal.connect(self.back_to_dashboard_from_encrypt)

        # Dashboard -> Decrypt
        self.dashboard_screen.decrypt_signal.connect(self.goto_decrypt)
        if hasattr(self.decrypt_screen, 'back_signal') and self.decrypt_screen.back_signal:
            self.decrypt_screen.back_signal.connect(self.back_to_dashboard_from_decrypt)

        # Dashboard -> Transfer
        self.dashboard_screen.transfer_signal.connect(self.goto_transfer)
        if hasattr(self.transfer_screen, 'back_signal'):
             self.transfer_screen.back_signal.connect(self.back_to_dashboard_from_transfer)

        # Dashboard -> AI Scan
        self.dashboard_screen.scan_signal.connect(self.goto_scan)
        # ✅ FIX: Ensure back signal is connected
        if hasattr(self.scan_screen, 'back_signal'):
            self.scan_screen.back_signal.connect(self.back_to_dashboard_from_scan)

    # --- NAVIGATION FUNCTIONS ---
    def goto_dashboard(self): 
        self.slide_transition(1, "left")

    def goto_login(self): 
        self.slide_transition(0, "right")
    
    def goto_encrypt(self): 
        self.slide_transition(2, "left")
        
    def back_to_dashboard_from_encrypt(self): 
        self.slide_transition(1, "right")

    def goto_decrypt(self): 
        self.slide_transition(3, "left")
        
    def back_to_dashboard_from_decrypt(self): 
        self.slide_transition(1, "right")

    def goto_transfer(self): 
        self.slide_transition(4, "left")
        
    def back_to_dashboard_from_transfer(self): 
        self.slide_transition(1, "right")

    def goto_scan(self): 
        self.slide_transition(5, "left") 

    def back_to_dashboard_from_scan(self): 
        self.slide_transition(1, "right") 

    # --- GLOBAL CLEANUP (FIX THREAD ERRORS) ---
    def closeEvent(self, event):
        """Force stop all threads in sub-windows when closing app"""
        # Stop Login Camera
        if hasattr(self.login_screen, 'closeEvent'):
            self.login_screen.closeEvent(event)
            
        # Stop Scan Thread
        if hasattr(self.scan_screen, 'go_back'):
            self.scan_screen.go_back() # Stops thread
            
        # Stop Transfer Threads
        if hasattr(self.transfer_screen, 'stop_all_threads'):
            self.transfer_screen.stop_all_threads()
            
        event.accept()

    # --- ANIMATION LOGIC ---
    def slide_transition(self, next_widget_idx, direction):
        current_widget = self.stack.currentWidget()
        next_widget = self.stack.widget(next_widget_idx)
        
        width = self.stack.width()
        height = self.stack.height()
        
        next_widget.setGeometry(0, 0, width, height)
        
        if direction == "left":
            offset_x = width 
            end_pos_current = QPoint(-width, 0)
        else:
            offset_x = -width
            end_pos_current = QPoint(width, 0)

        start_pos_next = QPoint(offset_x, 0)
        end_pos_next = QPoint(0, 0)

        next_widget.move(start_pos_next)
        next_widget.show()
        next_widget.raise_()

        self.anim_group = QParallelAnimationGroup()

        anim1 = QPropertyAnimation(current_widget, b"pos")
        anim1.setDuration(600)
        anim1.setStartValue(QPoint(0, 0))
        anim1.setEndValue(end_pos_current)
        anim1.setEasingCurve(QEasingCurve.InOutQuart)

        anim2 = QPropertyAnimation(next_widget, b"pos")
        anim2.setDuration(600)
        anim2.setStartValue(start_pos_next)
        anim2.setEndValue(end_pos_next)
        anim2.setEasingCurve(QEasingCurve.InOutQuart)

        self.anim_group.addAnimation(anim1)
        self.anim_group.addAnimation(anim2)
        
        def on_finished():
            self.stack.setCurrentIndex(next_widget_idx)
            current_widget.move(0, 0) 
            next_widget.move(0, 0)
            
        self.anim_group.finished.connect(on_finished)
        self.anim_group.start()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.showMaximized() 
    sys.exit(app.exec())