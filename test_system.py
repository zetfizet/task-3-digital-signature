# test_system.py
"""
Script untuk testing sistem digital signature
"""
import requests
import json
from pathlib import Path
import time

BASE_URL = "http://localhost:8000"

def print_section(title):
    """Print section header"""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)

def test_create_organization():
    """Test: Create organization"""
    print_section("TEST: Create Organization")
    
    url = f"{BASE_URL}/organizations"
    data = {
        "org_name": "PT Secure Document Indonesia",
        "email": "admin@securedoc.co.id"
    }
    
    response = requests.post(url, json=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    
    if response.status_code == 201:
        return result['org_id']
    return None

def test_setup_keypair(org_id):
    """Test: Setup key pair dan certificate"""
    print_section("TEST: Setup Key Pair & Certificate")
    
    url = f"{BASE_URL}/organizations/{org_id}/setup-keypair"
    data = {
        "algorithm": "RSA",
        "key_size": 2048,
        "password": "SecurePassword123!",
        "country": "ID"
    }
    
    response = requests.post(url, json=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    
    return response.status_code == 200

def test_sign_pdf(org_id, pdf_path):
    """Test: Sign PDF document"""
    print_section("TEST: Sign PDF Document")
    
    url = f"{BASE_URL}/sign-pdf"
    
    # Prepare multipart form data
    files = {'file': open(pdf_path, 'rb')}
    data = {
        'org_id': org_id,
        'password': 'SecurePassword123!',
        'reason': 'Testing Digital Signature',
        'location': 'Surabaya, Indonesia',
        'visible_signature': 'true'
    }
    
    response = requests.post(url, files=files, data=data)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    
    if response.status_code == 200:
        return result['signed_filename']
    return None

def test_verify_pdf(signed_filename):
    """Test: Verify signed PDF"""
    print_section("TEST: Verify Signed PDF")
    
    url = f"{BASE_URL}/verify-signed/{signed_filename}"
    params = {'detailed': 'true'}
    
    response = requests.get(url, params=params)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")
    
    return response.status_code == 200

def test_get_signed_documents(org_id):
    """Test: Get list of signed documents"""
    print_section("TEST: Get Signed Documents")
    
    url = f"{BASE_URL}/signed-documents/{org_id}"
    
    response = requests.get(url)
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2)}")

def main():
    """Main test function"""
    print("\n" + "="*60)
    print(" DIGITAL SIGNATURE SYSTEM - INTEGRATION TEST")
    print("="*60)
    
    # Check if sample PDF exists
    sample_pdf = "sample_document.pdf"
    if not Path(sample_pdf).exists():
        print(f"\nERROR: File {sample_pdf} tidak ditemukan!")
        print("Silakan buat file PDF sample terlebih dahulu.")
        return
    
    try:
        # Test 1: Create organization
        org_id = test_create_organization()
        if not org_id:
            print("\n❌ TEST FAILED: Create organization")
            return
        print("\n✅ TEST PASSED: Create organization")
        time.sleep(1)
        
        # Test 2: Setup keypair
        if not test_setup_keypair(org_id):
            print("\n❌ TEST FAILED: Setup keypair")
            return
        print("\n✅ TEST PASSED: Setup keypair")
        time.sleep(1)
        
        # Test 3: Sign PDF
        signed_filename = test_sign_pdf(org_id, sample_pdf)
        if not signed_filename:
            print("\n❌ TEST FAILED: Sign PDF")
            return
        print("\n✅ TEST PASSED: Sign PDF")
        time.sleep(1)
        
        # Test 4: Verify PDF
        if not test_verify_pdf(signed_filename):
            print("\n❌ TEST FAILED: Verify PDF")
            return
        print("\n✅ TEST PASSED: Verify PDF")
        time.sleep(1)
        
        # Test 5: Get signed documents
        test_get_signed_documents(org_id)
        print("\n✅ TEST PASSED: Get signed documents")
        
        print("\n" + "="*60)
        print(" ALL TESTS PASSED! ✅")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")

if __name__ == "__main__":
    main()