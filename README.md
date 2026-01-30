🔐 Secure Image Encryption System

A modern desktop security application built with Python + PySide6, providing secure login, image encryption/decryption, AI-based file scanning, and encrypted local file transfer with a premium animated UI.

🚀 Features
🔑 Secure Login System

Username + SHA-256 hashed password

Optional Face ID verification (OpenCV)

Supports multiple users

Secure fallback admin account

🖼️ Image Encryption & Decryption

AES-256 (Recommended)

DES (Legacy)

RSA Hybrid Encryption

Password-based key generation

Encrypted file saving with integrity

🤖 AI Threat Scanner (Simulated)

Entropy-based file analysis

Animated scan UI

Confidence-based safety result

Works on any file type

📡 Secure Local File Transfer

Discover devices on local network

No IP typing required (Share-it style)

AES encrypted transfer

Sender request → Receiver accept

Automatic decrypt on receive

Preview / open received files

🗂️ Project Structure
SECUREIMAGEENCRYPTION/
│
├── assets/
│   ├── icons/
│   └── style.qss
│
├── ui/
│   ├── components.py
│   ├── dashboard.py
│   ├── login.py
│   ├── encrypt.py
│   ├── decrypt.py
│   ├── scan.py
│   └── transfer.py
│
├── users/
│   └── users.txt          # User credentials (hashed)
│
├── main.py
├── .gitignore
└── README.md

👤 User Management
📄 users/users.txt format

Each user must be on one line:

username,sha256(password)

✅ Example
admin,8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918
karan,ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f

Username	Password
admin	admin
karan	password123
🔐 Generate Password Hash

Run once in Python:

import hashlib
print(hashlib.sha256("password123".encode()).hexdigest())


Copy the output into users.txt.

🧠 Login Flow

Enter username + password

Password is hashed (SHA-256)

Optional Face ID scan

User validated from users.txt

Dashboard opens on success

🛠️ Installation
1️⃣ Clone Repository
git clone https://github.com/karannaval88-sketch/SecureImageEncryption.git
cd SecureImageEncryption

2️⃣ Create Virtual Environment (Recommended)
python -m venv venv
venv\Scripts\activate   # Windows

3️⃣ Install Dependencies

Create requirements.txt manually (recommended):

PySide6
opencv-python
pycryptodome


Install:

pip install -r requirements.txt

4️⃣ Run Application
python main.py

🔒 Security Notes

Passwords are never stored in plain text

All encryption uses industry-standard algorithms

File transfers are encrypted end-to-end

No internet required (local network only)

⚠️ Important Notes

Camera access required for Face ID

Transfer works on same local network

RSA mode generates a private key file — store it safely

🧪 Tested On

Windows 10 / 11

Python 3.10+

PySide6

🧩 Future Enhancements

User registration screen

Per-user face profiles

Encryption history

Admin panel

Cloud sync (optional)

👨‍💻 Author

Karan Naval
Secure Image Encryption Project
Built with ❤️ using Python & PySide6