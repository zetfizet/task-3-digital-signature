# services/key_management.py - COMPLETE VERSION
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
import base64
from datetime import datetime, timezone
from bson import ObjectId
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from database import db
from config import config
import logging

logger = logging.getLogger(__name__)

class KeyManagementService:
    """Service untuk mengelola key pairs secara aman"""
    
    def __init__(self):
        # Master key untuk enkripsi private keys
        self.master_key = base64.b64decode(config.MASTER_KEY)
        if len(self.master_key) != 32:
            raise ValueError("MASTER_KEY harus 32 bytes (256 bits)")
    
    def generate_rsa_keypair(self, key_size: int = 2048):
        """
        Generate RSA key pair
        """
        logger.info(f"Generating RSA key pair ({key_size} bits)")
        
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
            backend=default_backend()
        )
        
        public_key = private_key.public_key()
        
        return private_key, public_key
    
    def generate_ecdsa_keypair(self):
        """
        Generate ECDSA key pair (P-256 curve)
        """
        logger.info("Generating ECDSA key pair (P-256)")
        
        private_key = ec.generate_private_key(
            ec.SECP256R1(),  # P-256 curve
            backend=default_backend()
        )
        
        public_key = private_key.public_key()
        
        return private_key, public_key
    
    def encrypt_private_key(self, private_key, password: str = None):
        """
        Encrypt private key menggunakan AES-256-GCM
        """
        # Serialize private key ke PEM format
        if password:
            encryption_algorithm = serialization.BestAvailableEncryption(
                password.encode()
            )
        else:
            encryption_algorithm = serialization.NoEncryption()
        
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=encryption_algorithm
        )
        
        # Encrypt dengan AES-GCM menggunakan master key
        aesgcm = AESGCM(self.master_key)
        nonce = os.urandom(12)  # 96-bit nonce untuk GCM
        
        encrypted_data = aesgcm.encrypt(nonce, private_pem, None)
        
        return {
            'encrypted_key': encrypted_data,
            'nonce': nonce,
            'salt': os.urandom(16)  # Salt untuk future use
        }
    
    def decrypt_private_key(self, encrypted_data: bytes, nonce: bytes, 
                           password: str = None):
        """
        Decrypt private key dari encrypted data
        """
        # Decrypt dengan AES-GCM
        aesgcm = AESGCM(self.master_key)
        private_pem = aesgcm.decrypt(nonce, encrypted_data, None)
        
        # Load private key
        if password:
            private_key = serialization.load_pem_private_key(
                private_pem,
                password=password.encode(),
                backend=default_backend()
            )
        else:
            private_key = serialization.load_pem_private_key(
                private_pem,
                password=None,
                backend=default_backend()
            )
        
        return private_key
    
    def save_keypair_to_db(self, org_id: ObjectId, private_key, public_key,
                           algorithm: str = "RSA", key_size: int = 2048,
                           password: str = None):
        """
        Save encrypted key pair ke MongoDB
        """
        logger.info(f"Saving key pair for org_id: {org_id}")
        
        # Encrypt private key
        encrypted_data = self.encrypt_private_key(private_key, password)
        
        # Serialize public key
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        # Prepare document
        keypair_doc = {
            'org_id': org_id,
            'encrypted_private_key': encrypted_data['encrypted_key'],
            'encryption_salt': encrypted_data['salt'],
            'encryption_nonce': encrypted_data['nonce'],
            'public_key_pem': public_pem.decode('utf-8'),
            'key_algorithm': algorithm,
            'key_size': key_size if algorithm == "RSA" else None,
            'created_at': datetime.now(timezone.utc)
        }
        
        # Check if keypair already exists
        existing = db.db.key_pairs.find_one({'org_id': org_id})
        if existing:
            # Update existing
            result = db.db.key_pairs.update_one(
                {'org_id': org_id},
                {'$set': keypair_doc}
            )
            logger.info(f"Updated existing key pair for org_id: {org_id}")
            return existing['_id']
        else:
            # Insert new
            result = db.db.key_pairs.insert_one(keypair_doc)
            logger.info(f"Inserted new key pair with ID: {result.inserted_id}")
            return result.inserted_id
    
    def load_keypair_from_db(self, org_id: ObjectId, password: str = None):
        """
        Load dan decrypt key pair dari MongoDB
        """
        logger.info(f"Loading key pair for org_id: {org_id}")
        
        keypair_doc = db.db.key_pairs.find_one({'org_id': org_id})
        
        if not keypair_doc:
            raise ValueError(f"Key pair tidak ditemukan untuk org_id: {org_id}")
        
        # Decrypt private key
        private_key = self.decrypt_private_key(
            keypair_doc['encrypted_private_key'],
            keypair_doc['encryption_nonce'],
            password
        )
        
        # Load public key
        public_key = serialization.load_pem_public_key(
            keypair_doc['public_key_pem'].encode('utf-8'),
            backend=default_backend()
        )
        
        return private_key, public_key
    
    def has_keypair(self, org_id: ObjectId) -> bool:
        """Check apakah organization sudah memiliki key pair"""
        return db.db.key_pairs.find_one({'org_id': org_id}) is not None
    
    def delete_keypair(self, org_id: ObjectId):
        """Delete key pair untuk organization"""
        logger.info(f"Deleting key pair for org_id: {org_id}")
        result = db.db.key_pairs.delete_one({'org_id': org_id})
        return result.deleted_count > 0
    
    def get_keypair_info(self, org_id: ObjectId):
        """Get information about key pair tanpa decrypt"""
        keypair_doc = db.db.key_pairs.find_one({'org_id': org_id})
        
        if not keypair_doc:
            return None
        
        return {
            'algorithm': keypair_doc.get('key_algorithm'),
            'key_size': keypair_doc.get('key_size'),
            'created_at': keypair_doc.get('created_at')
        }