# tests/test_key_management.py
import pytest
from services.key_management import KeyManagementService
from bson import ObjectId

@pytest.fixture
def key_service():
    return KeyManagementService()

def test_generate_rsa_keypair(key_service):
    """Test RSA key pair generation"""
    private_key, public_key = key_service.generate_rsa_keypair(2048)
    assert private_key is not None
    assert public_key is not None

def test_encrypt_decrypt_private_key(key_service):
    """Test private key encryption/decryption"""
    private_key, _ = key_service.generate_rsa_keypair(2048)
    
    # Encrypt
    encrypted = key_service.encrypt_private_key(private_key, "password123")
    assert 'encrypted_key' in encrypted
    assert 'nonce' in encrypted
    
    # Decrypt
    decrypted = key_service.decrypt_private_key(
        encrypted['encrypted_key'],
        encrypted['nonce'],
        "password123"
    )
    assert decrypted is not None

# Run: pytest tests/ -v