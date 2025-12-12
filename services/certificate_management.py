# services/certificate_management.py - FINAL VERSION
from cryptography import x509
from cryptography.x509.oid import NameOID, ExtensionOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.backends import default_backend
from datetime import datetime, timedelta, timezone
from bson import ObjectId
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from database import db
from config import config
import logging

logger = logging.getLogger(__name__)

class CertificateManagementService:
    """Service untuk mengelola X.509 certificates"""
    
    def generate_self_signed_certificate(self, private_key, public_key,
                                        org_name: str, email: str,
                                        country: str = "ID",
                                        validity_days: int = None):
        """Generate self-signed X.509 certificate"""
        if validity_days is None:
            validity_days = config.CERT_VALIDITY_DAYS
        
        logger.info(f"Generating self-signed certificate for {org_name}")
        
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, country),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, org_name),
            x509.NameAttribute(NameOID.COMMON_NAME, org_name),
            x509.NameAttribute(NameOID.EMAIL_ADDRESS, email),
        ])
        
        serial_number = x509.random_serial_number()
        now = datetime.now(timezone.utc)
        
        cert_builder = x509.CertificateBuilder()
        cert_builder = cert_builder.subject_name(subject)
        cert_builder = cert_builder.issuer_name(issuer)
        cert_builder = cert_builder.public_key(public_key)
        cert_builder = cert_builder.serial_number(serial_number)
        cert_builder = cert_builder.not_valid_before(now)
        cert_builder = cert_builder.not_valid_after(now + timedelta(days=validity_days))
        
        cert_builder = cert_builder.add_extension(
            x509.SubjectAlternativeName([x509.RFC822Name(email)]),
            critical=False
        )
        
        cert_builder = cert_builder.add_extension(
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True
        )
        
        cert_builder = cert_builder.add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_encipherment=False,
                content_commitment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False
            ),
            critical=True
        )
        
        certificate = cert_builder.sign(
            private_key=private_key,
            algorithm=hashes.SHA256(),
            backend=default_backend()
        )
        
        logger.info(f"Certificate generated with serial: {serial_number}")
        return certificate
    
    def save_certificate_to_db(self, org_id: ObjectId, certificate):
        """Save certificate ke MongoDB"""
        logger.info(f"Saving certificate for org_id: {org_id}")
        
        cert_pem = certificate.public_bytes(
            encoding=serialization.Encoding.PEM
        ).decode('utf-8')
        
        subject_dn = {}
        for attr in certificate.subject:
            subject_dn[attr.oid._name] = attr.value
        
        issuer_dn = {}
        for attr in certificate.issuer:
            issuer_dn[attr.oid._name] = attr.value
        
        fingerprint = certificate.fingerprint(hashes.SHA256()).hex()
        
        cert_doc = {
            'org_id': org_id,
            'certificate_pem': cert_pem,
            'serial_number': str(certificate.serial_number),
            'subject_dn': subject_dn,
            'issuer_dn': issuer_dn,
            'valid_from': certificate.not_valid_before_utc,
            'valid_until': certificate.not_valid_after_utc,
            'fingerprint_sha256': fingerprint,
            'is_self_signed': certificate.issuer == certificate.subject,
            'created_at': datetime.now(timezone.utc)
        }
        
        result = db.db.certificates.insert_one(cert_doc)
        logger.info(f"Certificate saved with ID: {result.inserted_id}")
        return result.inserted_id
    
    def load_certificate_from_db(self, org_id: ObjectId):
        """Load certificate dari MongoDB"""
        logger.info(f"Loading certificate for org_id: {org_id}")
        
        cert_doc = db.db.certificates.find_one(
            {'org_id': org_id},
            sort=[('created_at', -1)]
        )
        
        if not cert_doc:
            raise ValueError(f"Certificate tidak ditemukan untuk org_id: {org_id}")
        
        certificate = x509.load_pem_x509_certificate(
            cert_doc['certificate_pem'].encode('utf-8'),
            backend=default_backend()
        )
        
        return certificate
    
    def get_certificate_info(self, certificate):
        """Extract informasi dari certificate"""
        subject_cn = None
        for attr in certificate.subject:
            if attr.oid == NameOID.COMMON_NAME:
                subject_cn = attr.value
                break
        
        now = datetime.now(timezone.utc)
        valid_until = certificate.not_valid_after_utc
        
        return {
            'subject_cn': subject_cn,
            'serial_number': certificate.serial_number,
            'valid_from': certificate.not_valid_before_utc,
            'valid_until': valid_until,
            'fingerprint': certificate.fingerprint(hashes.SHA256()).hex(),
            'is_expired': now > valid_until
        }
    
    def get_detailed_cert_info(self, certificate):
        """Get detailed certificate information"""
        subject_dict = {}
        for attr in certificate.subject:
            subject_dict[attr.oid._name] = attr.value
        
        issuer_dict = {}
        for attr in certificate.issuer:
            issuer_dict[attr.oid._name] = attr.value
        
        fingerprint_sha256 = certificate.fingerprint(hashes.SHA256()).hex()
        fingerprint_sha1 = certificate.fingerprint(hashes.SHA1()).hex()
        
        return {
            'subject': subject_dict,
            'issuer': issuer_dict,
            'serial_number': str(certificate.serial_number),
            'version': certificate.version.name,
            'signature_algorithm': certificate.signature_algorithm_oid._name,
            'valid_from': certificate.not_valid_before_utc.isoformat(),
            'valid_until': certificate.not_valid_after_utc.isoformat(),
            'fingerprint_sha256': fingerprint_sha256,
            'fingerprint_sha1': fingerprint_sha1,
            'is_self_signed': certificate.issuer == certificate.subject
        }