# Digital Signature System - PDF Signing & Verification

A comprehensive web-based digital signature system for signing and verifying PDF documents using PKI (Public Key Infrastructure) technology. Built with Python, FastAPI, and MongoDB.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![MongoDB](https://img.shields.io/badge/MongoDB-7.0+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 🌟 Features

### Core Functionality
- ✅ **Organization Management** - Create and manage multiple organizations
- ✅ **Keypair Generation** - RSA-2048 and ECDSA P-256 support
- ✅ **Certificate Management** - X.509 self-signed certificates
- ✅ **PDF Signing** - PKCS#7/CMS digital signatures (PAdES-BES compatible)
- ✅ **PDF Verification** - Validate signatures and extract certificate information
- ✅ **Password Protection** - AES-256-GCM encrypted private key storage

### Security Features
- 🔐 RSA-2048 bit key encryption
- 🔐 AES-256-GCM for private key storage
- 🔐 PKCS#7/CMS signature format
- 🔐 SHA-256 document hashing
- 🔐 Password-protected keypairs
- 🔐 Self-signed X.509 certificates (10-year validity)

### User Interface
- 📱 Responsive web interface
- 📄 Organization management dashboard
- ✍️ PDF signing with custom metadata (reason, location)
- ✓ PDF verification with detailed certificate info
- 📥 Download signed documents
- 📋 View all signed documents history

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- MongoDB 7.0 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/digital-signature-system.git
cd digital-signature-system
```

2. **Create virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure MongoDB**

Edit `config.py`:
```python
MONGODB_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "digital_signature_db"
```

5. **Run the application**
```bash
python main.py
```

6. **Access the application**
```
http://localhost:8000
```

## 📦 Dependencies
```txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6
pymongo==4.6.0
cryptography==41.0.7
pyhanko==0.21.0
pyhanko-certvalidator==0.26.3
python-dotenv==1.0.0
```

## 🏗️ Project Structure
```
digital-signature-system/
├── main.py                     # FastAPI application entry point
├── config.py                   # Configuration settings
├── database.py                 # MongoDB connection
├── requirements.txt            # Python dependencies
├── services/
│   ├── organization_service.py     # Organization management
│   ├── key_management.py           # RSA/ECDSA keypair generation
│   ├── certificate_management.py   # X.509 certificate handling
│   ├── pdf_signing.py              # PDF digital signing
│   └── pdf_verification.py         # Signature verification
├── templates/
│   ├── index.html              # Homepage
│   ├── organizations.html      # Organization dashboard
│   ├── sign.html               # PDF signing page
│   ├── verify.html             # PDF verification page
│   └── documents.html          # Signed documents list
├── static/
│   ├── css/
│   │   └── style.css          # Styling
│   └── js/
│       └── app.js             # Frontend logic
├── uploads/                    # Temporary upload directory
├── signed_documents/           # Signed PDF storage
└── README.md
```

## 💻 Usage

### 1. Create Organization

1. Navigate to **Organizations** page
2. Click **Create New Organization**
3. Fill in organization details:
   - Organization Name
   - Email Address
   - Country Code (2 letters)
4. Click **Create**
5. Click **Setup Keypair & Certificate** to generate:
   - RSA-2048 keypair
   - X.509 self-signed certificate

### 2. Sign PDF Document

1. Go to **Sign Document** page
2. Select organization from dropdown
3. Upload PDF file
4. (Optional) Enter password if keypair is protected
5. Fill in signing details:
   - Reason (e.g., "Document Approval")
   - Location (e.g., "Surabaya, Indonesia")
6. Click **Sign Document**
7. Download signed PDF

### 3. Verify PDF Signature

1. Go to **Verify Signature** page
2. Upload signed PDF
3. View verification results:
   - ✓ Signature validity
   - ✓ Document integrity
   - ✓ Signer information
   - ✓ Certificate details
   - ✓ Signing timestamp

### 4. View Signed Documents

1. Navigate to **Documents** page
2. View all signed documents with:
   - Original filename
   - Signer information
   - Signing timestamp
   - Download link

## 🔧 API Endpoints

### Organizations
```http
GET    /api/organizations                    # List all organizations
POST   /api/organizations                    # Create organization
POST   /api/organizations/{id}/setup-keypair # Generate keypair & certificate
```

### PDF Operations
```http
POST   /api/sign-pdf                        # Sign PDF document
POST   /api/verify-pdf                      # Verify PDF signature
GET    /api/documents                       # List signed documents
GET    /api/download-signed/{filename}      # Download signed PDF
```

## 🛡️ Security Considerations

### Production Deployment

1. **Change MongoDB credentials**
```python
MONGODB_URI = "mongodb://username:password@localhost:27017/"
```

2. **Enable HTTPS**
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --ssl-keyfile key.pem --ssl-certfile cert.pem
```

3. **Set strong passwords** for keypair encryption

4. **Implement user authentication** (not included in this version)

5. **Add rate limiting** for API endpoints

6. **Regular backups** of MongoDB database

7. **Use environment variables** for sensitive data:
```python
import os
MONGODB_URI = os.getenv("MONGODB_URI")
SECRET_KEY = os.getenv("SECRET_KEY")
```

## 📚 Technical Details

### Cryptographic Algorithms

- **Asymmetric Encryption**: RSA-2048 or ECDSA P-256
- **Symmetric Encryption**: AES-256-GCM (for private key storage)
- **Hashing**: SHA-256
- **Signature Format**: PKCS#7/CMS (PAdES-BES compatible)
- **Certificate Format**: X.509 v3

### Database Schema

**organizations**
```javascript
{
  _id: ObjectId,
  name: String,
  email: String,
  country: String,
  created_at: DateTime
}
```

**key_pairs**
```javascript
{
  _id: ObjectId,
  org_id: ObjectId,
  algorithm: String,  // "RSA-2048" or "ECDSA-P256"
  encrypted_private_key: Binary,
  public_key: Binary,
  encryption_salt: Binary,
  encryption_iv: Binary,
  encryption_tag: Binary,
  has_password: Boolean,
  created_at: DateTime
}
```

**certificates**
```javascript
{
  _id: ObjectId,
  org_id: ObjectId,
  certificate: Binary,
  serial_number: String,
  subject_cn: String,
  issuer_cn: String,
  valid_from: DateTime,
  valid_until: DateTime,
  fingerprint_sha256: String,
  created_at: DateTime
}
```

**signed_documents**
```javascript
{
  _id: ObjectId,
  org_id: ObjectId,
  original_filename: String,
  signed_filename: String,
  file_path: String,
  signature_hash: String,
  signed_at: DateTime,
  signer_cn: String,
  certificate_id: ObjectId,
  reason: String,
  location: String
}
```

## 🐛 Troubleshooting

### MongoDB Connection Error
```bash
# Start MongoDB service
# Windows
net start MongoDB

# Linux
sudo systemctl start mongod

# macOS
brew services start mongodb-community
```

### Port Already in Use
```bash
# Change port in main.py
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)  # Change to 8001
```

### Module Not Found
```bash
pip install -r requirements.txt --upgrade
```

## 🙏 Acknowledgments

- [pyHanko](https://github.com/MatthiasValvekens/pyHanko) - PDF signing library
- [FastAPI](https://fastapi.tiangolo.com/) - Modern web framework
- [cryptography](https://cryptography.io/) - Cryptographic recipes
- [MongoDB](https://www.mongodb.com/) - NoSQL database

---

**Note**: This is an educational/demonstration project. For production use, please implement additional security measures and consider using a trusted Certificate Authority (CA) instead of self-signed certificates.