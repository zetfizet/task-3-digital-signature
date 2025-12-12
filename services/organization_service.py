# services/organization_service.py - COMPLETE VERSION
from bson import ObjectId
from datetime import datetime, timezone
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from database import db
from services.key_management import KeyManagementService
from services.certificate_management import CertificateManagementService
import logging

logger = logging.getLogger(__name__)

class OrganizationService:
    """Service untuk mengelola organizations"""
    
    def __init__(self):
        self.key_service = KeyManagementService()
        self.cert_service = CertificateManagementService()
    
    def create_organization(self, org_name: str, email: str):
        """
        Create new organization
        """
        logger.info(f"Creating organization: {org_name}")
        
        # Check if email already exists
        existing = db.db.organizations.find_one({'email': email})
        if existing:
            raise ValueError(f"Organization dengan email {email} sudah ada")
        
        org_doc = {
            'org_name': org_name,
            'email': email,
            'created_at': datetime.now(timezone.utc),
            'has_keypair': False
        }
        
        result = db.db.organizations.insert_one(org_doc)
        logger.info(f"Organization created with ID: {result.inserted_id}")
        
        return result.inserted_id
    
    def setup_keypair_and_certificate(self, org_id: ObjectId, 
                                     algorithm: str = "RSA",
                                     key_size: int = 2048,
                                     password: str = None,
                                     country: str = "ID"):
        """
        Setup key pair dan certificate untuk organization
        """
        logger.info(f"Setting up keypair and certificate for org_id: {org_id}")
        
        # Get organization info
        org = db.db.organizations.find_one({'_id': org_id})
        if not org:
            raise ValueError(f"Organization tidak ditemukan: {org_id}")
        
        # Generate key pair
        if algorithm == "RSA":
            private_key, public_key = self.key_service.generate_rsa_keypair(key_size)
        elif algorithm == "ECDSA":
            private_key, public_key = self.key_service.generate_ecdsa_keypair()
        else:
            raise ValueError(f"Algorithm tidak didukung: {algorithm}")
        
        # Save key pair
        keypair_id = self.key_service.save_keypair_to_db(
            org_id=org_id,
            private_key=private_key,
            public_key=public_key,
            algorithm=algorithm,
            key_size=key_size if algorithm == "RSA" else None,
            password=password
        )
        
        # Generate self-signed certificate
        certificate = self.cert_service.generate_self_signed_certificate(
            private_key=private_key,
            public_key=public_key,
            org_name=org['org_name'],
            email=org['email'],
            country=country
        )
        
        # Save certificate
        cert_id = self.cert_service.save_certificate_to_db(
            org_id=org_id,
            certificate=certificate
        )
        
        # Update organization
        db.db.organizations.update_one(
            {'_id': org_id},
            {'$set': {'has_keypair': True}}
        )
        
        # Get certificate info
        cert_info = self.cert_service.get_certificate_info(certificate)
        
        logger.info(f"Keypair and certificate setup completed for org_id: {org_id}")
        
        return {
            'success': True,
            'keypair_id': str(keypair_id),
            'certificate_id': str(cert_id),
            'certificate_info': cert_info,
            'algorithm': algorithm,
            'key_size': key_size if algorithm == "RSA" else None
        }
    
    def get_organization(self, org_id: ObjectId):
        """Get organization by ID"""
        org = db.db.organizations.find_one({'_id': org_id})
        if org:
            org['_id'] = str(org['_id'])
            # Convert datetime to string if needed
            if 'created_at' in org and hasattr(org['created_at'], 'isoformat'):
                org['created_at'] = org['created_at'].isoformat()
        return org
    
    def get_organization_by_email(self, email: str):
        """Get organization by email"""
        org = db.db.organizations.find_one({'email': email})
        if org:
            org['_id'] = str(org['_id'])
            if 'created_at' in org and hasattr(org['created_at'], 'isoformat'):
                org['created_at'] = org['created_at'].isoformat()
        return org
    
    def list_organizations(self):
        """List all organizations"""
        orgs = list(db.db.organizations.find())
        for org in orgs:
            org['_id'] = str(org['_id'])
            # Convert datetime to string
            if 'created_at' in org and hasattr(org['created_at'], 'isoformat'):
                org['created_at'] = org['created_at'].isoformat()
        return orgs
    
    def delete_organization(self, org_id: ObjectId):
        """Delete organization and all related data"""
        logger.info(f"Deleting organization: {org_id}")
        
        # Delete key pairs
        db.db.key_pairs.delete_many({'org_id': org_id})
        
        # Delete certificates
        db.db.certificates.delete_many({'org_id': org_id})
        
        # Delete signed documents metadata
        db.db.signed_documents.delete_many({'org_id': org_id})
        
        # Delete organization
        result = db.db.organizations.delete_one({'_id': org_id})
        
        logger.info(f"Organization deleted: {org_id}")
        
        return result.deleted_count > 0
    
    def update_organization(self, org_id: ObjectId, org_name: str = None, email: str = None):
        """Update organization information"""
        logger.info(f"Updating organization: {org_id}")
        
        update_data = {}
        if org_name:
            update_data['org_name'] = org_name
        if email:
            # Check if email is already used by another organization
            existing = db.db.organizations.find_one({
                'email': email,
                '_id': {'$ne': org_id}
            })
            if existing:
                raise ValueError(f"Email {email} sudah digunakan oleh organization lain")
            update_data['email'] = email
        
        if not update_data:
            raise ValueError("No data to update")
        
        result = db.db.organizations.update_one(
            {'_id': org_id},
            {'$set': update_data}
        )
        
        logger.info(f"Organization updated: {org_id}")
        
        return result.modified_count > 0