# tests/test_integration.py
import pytest
from fastapi.testclient import TestClient
from main import app
import os

client = TestClient(app)

def test_complete_workflow():
    """Test complete signing workflow"""
    
    # 1. Create organization
    response = client.post("/organizations", json={
        "org_name": "Test Org",
        "email": "test@example.com"
    })
    assert response.status_code == 201
    org_id = response.json()['org_id']
    
    # 2. Setup keypair
    response = client.post(f"/organizations/{org_id}/setup-keypair", json={
        "algorithm": "RSA",
        "key_size": 2048,
        "password": "test123"
    })
    assert response.status_code == 200
    
    # 3. Sign PDF
    with open("sample_document.pdf", "rb") as f:
        response = client.post("/sign-pdf", 
            files={"file": f},
            data={
                "org_id": org_id,
                "password": "test123"
            }
        )
    assert response.status_code == 200
    signed_filename = response.json()['signed_filename']
    
    # 4. Verify PDF
    response = client.get(f"/verify-signed/{signed_filename}")
    assert response.status_code == 200
    assert response.json()['all_signatures_valid'] == True