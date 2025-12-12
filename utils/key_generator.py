# utils/key_generator.py
"""
Utility untuk generate master key
"""
import os
import base64

def generate_master_key():
    """Generate 32-byte master key untuk enkripsi"""
    key = os.urandom(32)
    key_b64 = base64.b64encode(key).decode('utf-8')
    
    print("="*60)
    print(" MASTER KEY GENERATOR")
    print("="*60)
    print("\nGenerated Master Key (Base64):")
    print(key_b64)
    print("\nAdd this to your .env file:")
    print(f"MASTER_KEY={key_b64}")
    print("\n⚠️  IMPORTANT: Keep this key secure and never commit to Git!")
    print("="*60)
    
    return key_b64

if __name__ == "__main__":
    generate_master_key()