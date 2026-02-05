import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget, QVBoxLayout
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, QParallelAnimationGroup

# --- SCREEN IMPORTS ---
try:
    from ui.login import LoginWindow
    from ui.dashboard import DashboardWindow
    from ui.encrypt import EncryptWindow 
    from ui.decrypt import DecryptWindow
    from ui.transfer import TransferWindow
    from ui.scan import ScanWindow 
except ImportError as e:
    print(f"CRITICAL ERROR: Could not import a screen. Check your 'ui' folder filenames.\nError: {e}")
    sys.exit(1)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Secure Image Encryption")
        
        # ✅ FIX: Reduced Minimum Size to fit 1366x768 screens safely
        # This ensures that if the user exits full screen, the window doesn't break
        self.setMinimumSize(900, 550) 
        self.resize(1050, 600) 

        # 1. Main Container (Dark Gradient Background)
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

        # 2. Stacked Widget (Holds all screens)
        self.stack = QStackedWidget(self.container)
        self.stack.setStyleSheet("background: transparent;")
        
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        # 3. Initialize Screens
        self.login_screen = LoginWindow()
        self.dashboard_screen = DashboardWindow()
        self.encrypt_screen = EncryptWindow()
        self.decrypt_screen = DecryptWindow()
        self.transfer_screen = TransferWindow()
        self.scan_screen = ScanWindow() 

        # 4. Add Screens to Stack (Order Matters for Indexing)
        self.stack.addWidget(self.login_screen)         # Index 0
        self.stack.addWidget(self.dashboard_screen)     # Index 1
        self.stack.addWidget(self.encrypt_screen)       # Index 2
        self.stack.addWidget(self.decrypt_screen)       # Index 3
        self.stack.addWidget(self.transfer_screen)      # Index 4
        self.stack.addWidget(self.scan_screen)          # Index 5 

        # 5. --- CONNECT SIGNALS (Navigation) ---
        
        # Login -> Dashboard
        if hasattr(self.login_screen, 'login_success'):
            self.login_screen.login_success.connect(self.goto_dashboard)
        
        # Dashboard -> Logout
        self.dashboard_screen.logout_signal.connect(self.goto_login)
        
        # Dashboard -> Encrypt
        self.dashboard_screen.encrypt_signal.connect(self.goto_encrypt)
        self.encrypt_screen.back_signal.connect(self.back_to_dashboard_from_encrypt)

        # Dashboard -> Decrypt
        self.dashboard_screen.decrypt_signal.connect(self.goto_decrypt)
        self.decrypt_screen.back_signal.connect(self.back_to_dashboard_from_decrypt)

        # Dashboard -> Transfer
        self.dashboard_screen.transfer_signal.connect(self.goto_transfer)
        if hasattr(self.transfer_screen, 'back_signal'):
             self.transfer_screen.back_signal.connect(self.back_to_dashboard_from_transfer)

        # Dashboard -> AI Scan
        self.dashboard_screen.scan_signal.connect(self.goto_scan)
        if hasattr(self.scan_screen, 'back_signal'):
            self.scan_screen.back_signal.connect(self.back_to_dashboard_from_scan)

    # --- NAVIGATION ACTIONS ---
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

    # --- APP LIFECYCLE ---
    def closeEvent(self, event):
        """Clean shutdown for threads (Cameras, Servers, Scanners)"""
        # Stop Login Camera if running
        if hasattr(self.login_screen, 'stop_camera_view'):
             self.login_screen.stop_camera_view()
            
        # Stop Scan Thread
        if hasattr(self.scan_screen, 'go_back'):
            self.scan_screen.go_back() 
            
        # Stop Transfer Server/Receiver
        if hasattr(self.transfer_screen, 'stop_all_threads'):
            self.transfer_screen.stop_all_threads()
            
        event.accept()

    # --- ANIMATION ENGINE ---
    def slide_transition(self, next_widget_idx, direction):
        """Smoothly slides between screens"""
        current_widget = self.stack.currentWidget()
        next_widget = self.stack.widget(next_widget_idx)
        
        # Ensure sizes match for animation
        width = self.stack.width()
        height = self.stack.height()
        next_widget.setGeometry(0, 0, width, height)
        
        # Calculate positions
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

        # Create Animation Group
        self.anim_group = QParallelAnimationGroup()

        anim1 = QPropertyAnimation(current_widget, b"pos")
        anim1.setDuration(500) # 500ms is a snappy, premium speed
        anim1.setStartValue(QPoint(0, 0))
        anim1.setEndValue(end_pos_current)
        anim1.setEasingCurve(QEasingCurve.InOutQuart)

        anim2 = QPropertyAnimation(next_widget, b"pos")
        anim2.setDuration(500)
        anim2.setStartValue(start_pos_next)
        anim2.setEndValue(end_pos_next)
        anim2.setEasingCurve(QEasingCurve.InOutQuart)

        self.anim_group.addAnimation(anim1)
        self.anim_group.addAnimation(anim2)
        
        # Cleanup after animation
        def on_finished():
            self.stack.setCurrentIndex(next_widget_idx)
            current_widget.move(0, 0) 
            next_widget.move(0, 0)
            
        self.anim_group.finished.connect(on_finished)
        self.anim_group.start()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    
    # ✅ FIX: Force application to open in Full Screen (Maximized)
    window.showMaximized() 
    
    sys.exit(app.exec())