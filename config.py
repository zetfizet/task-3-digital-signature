# config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # MongoDB
    MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
    DATABASE_NAME = os.getenv("DATABASE_NAME", "digital-signature")
    
    # Security
    MASTER_KEY = os.getenv("MASTER_KEY")  # 32-byte key untuk enkripsi
    if not MASTER_KEY:
        raise ValueError("MASTER_KEY harus diset di environment variable")
    
    # File Storage
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./uploads")
    SIGNED_FOLDER = os.getenv("SIGNED_FOLDER", "./signed_documents")
    
    # Certificate Settings
    CERT_VALIDITY_DAYS = int(os.getenv("CERT_VALIDITY_DAYS", "3650"))  # 10 tahun
    
    # Server
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8000"))

config = Config()