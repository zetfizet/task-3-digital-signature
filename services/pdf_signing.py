# services/pdf_signing.py - COMPLETE WORKING VERSION
from pyhanko.sign import signers
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign.signers.pdf_signer import PdfSignatureMetadata
from pyhanko.sign.fields import SigFieldSpec
from pyhanko.pdf_utils.text import TextBoxStyle
from pyhanko.stamp import TextStampStyle
from cryptography.hazmat.primitives import serialization
from datetime import datetime, timezone
import os
import sys
import tempfile
from bson import ObjectId

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from database import db
from services.key_management import KeyManagementService
from services.certificate_management import CertificateManagementService
import logging

logger = logging.getLogger(__name__)

class PDFSigningService:
    """Service untuk menandatangani PDF dengan digital signature"""
    
    def __init__(self):
        self.key_service = KeyManagementService()
        self.cert_service = CertificateManagementService()
    
    def sign_pdf_sync(self, org_id: ObjectId, input_pdf_path: str, 
                     output_pdf_path: str, password: str = None,
                     reason: str = "Document Approval",
                     location: str = "Surabaya, Indonesia",
                     contact_info: str = None,
                     visible_signature: bool = True):
        """Sign PDF with optional visible signature"""
        logger.info(f"Starting PDF signing for org_id: {org_id}")
        
        temp_key_file = None
        temp_cert_file = None
        
        try:
            if not os.path.exists(input_pdf_path):
                raise FileNotFoundError(f"Input PDF not found: {input_pdf_path}")
            
            # Load key pair
            logger.info("Loading key pair...")
            actual_password = password if password and password.strip() else None
            private_key, public_key = self.key_service.load_keypair_from_db(org_id, actual_password)
            
            # Load certificate
            logger.info("Loading certificate...")
            certificate = self.cert_service.load_certificate_from_db(org_id)
            cert_info = self.cert_service.get_certificate_info(certificate)
            logger.info(f"Certificate loaded for: {cert_info['subject_cn']}")
            
            # Create temp files
            temp_key_file = tempfile.NamedTemporaryFile(mode='wb', suffix='.key', delete=False)
            private_key_pem = private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            )
            temp_key_file.write(private_key_pem)
            temp_key_file.close()
            
            temp_cert_file = tempfile.NamedTemporaryFile(mode='wb', suffix='.crt', delete=False)
            cert_pem = certificate.public_bytes(serialization.Encoding.PEM)
            temp_cert_file.write(cert_pem)
            temp_cert_file.close()
            
            # Create signer
            logger.info("Creating signer...")
            signer = signers.SimpleSigner.load(
                key_file=temp_key_file.name,
                cert_file=temp_cert_file.name,
                key_passphrase=None
            )
            
            logger.info(f"Signing PDF (visible: {visible_signature})...")
            
            # Sign
            with open(input_pdf_path, 'rb') as inf:
                w = IncrementalPdfFileWriter(inf, strict=False)
                
                if visible_signature:
                    # Create visible signature with custom appearance
                    logger.info("Creating visible signature appearance...")
                    
                    # Create signature timestamp
                    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
                    
                    # Create text stamp style
                    stamp_style = TextStampStyle(
                        stamp_text=(
                            f"Digitally signed by\n"
                            f"%(signer)s\n"
                            f"Date: {timestamp}\n"
                            f"Reason: {reason}"
                        ),
                        text_box_style=TextBoxStyle(
                            font_size=9,
                            leading=11
                        ),
                        border_width=1
                    )
                    
                    # Signature metadata
                    signature_meta = PdfSignatureMetadata(
                        field_name='Signature1',
                        reason=reason,
                        location=location,
                        name=cert_info['subject_cn']
                    )
                    
                    # Create field spec
                    new_field_spec = SigFieldSpec(
                        sig_field_name='Signature1',
                        box=(10, 10, 310, 90)
                    )
                    
                    # Create PdfSigner
                    pdf_signer = signers.PdfSigner(
                        signature_meta=signature_meta,
                        signer=signer,
                        stamp_style=stamp_style,
                        new_field_spec=new_field_spec  # Pass here
                    )
                    
                    # Sign (no new_field_spec parameter)
                    out = pdf_signer.sign_pdf(w, existing_fields_only=False)
                    
                else:
                    # Invisible signature
                    logger.info("Creating invisible signature...")
                    
                    # Signature metadata
                    signature_meta = PdfSignatureMetadata(
                        field_name='Signature1',
                        reason=reason,
                        location=location,
                        name=cert_info['subject_cn']
                    )
                    
                    # Create field spec without box
                    new_field_spec = SigFieldSpec(
                        sig_field_name='Signature1',
                        box=None
                    )
                    
                    # Sign without stamp
                    out = signers.sign_pdf(
                        w,
                        signature_meta=signature_meta,
                        signer=signer,
                        existing_fields_only=False,
                        new_field_spec=new_field_spec
                    )
                
                # Write
                logger.info(f"Writing to: {output_pdf_path}")
                with open(output_pdf_path, 'wb') as outf:
                    outf.write(out.getbuffer())
            
            # Clean up temp files
            if temp_key_file and os.path.exists(temp_key_file.name):
                os.unlink(temp_key_file.name)
            if temp_cert_file and os.path.exists(temp_cert_file.name):
                os.unlink(temp_cert_file.name)
            
            # Calculate hash
            import hashlib
            with open(output_pdf_path, 'rb') as f:
                signature_hash = hashlib.sha256(f.read()).hexdigest()
            
            # Save to DB
            cert_doc = db.db.certificates.find_one(
                {'org_id': org_id}, 
                sort=[('created_at', -1)]
            )
            
            if not cert_doc:
                raise Exception("Certificate not found")
            
            doc_metadata = {
                'org_id': org_id,
                'original_filename': os.path.basename(input_pdf_path),
                'signed_filename': os.path.basename(output_pdf_path),
                'file_path': output_pdf_path,
                'signature_hash': signature_hash,
                'signed_at': datetime.now(timezone.utc),
                'signer_cn': cert_info['subject_cn'],
                'certificate_id': cert_doc['_id'],
                'reason': reason,
                'location': location,
                'visible_signature': visible_signature
            }
            
            result = db.db.signed_documents.insert_one(doc_metadata)
            
            logger.info("PDF signed successfully!")
            
            return {
                'success': True,
                'signed_pdf_path': output_pdf_path,
                'signed_filename': os.path.basename(output_pdf_path),
                'signature_hash': signature_hash,
                'signer': cert_info['subject_cn'],
                'signed_at': datetime.now(timezone.utc).isoformat(),
                'document_id': str(result.inserted_id)
            }
            
        except Exception as e:
            logger.error(f"Error signing PDF: {str(e)}", exc_info=True)
            
            # Cleanup on error
            try:
                if temp_key_file and os.path.exists(temp_key_file.name):
                    os.unlink(temp_key_file.name)
                if temp_cert_file and os.path.exists(temp_cert_file.name):
                    os.unlink(temp_cert_file.name)
            except:
                pass
            
            raise Exception(f"Gagal menandatangani PDF: {str(e)}")
    
    async def sign_pdf_async(self, org_id: ObjectId, input_pdf_path: str, 
                            output_pdf_path: str, password: str = None,
                            reason: str = "Document Approval",
                            location: str = "Surabaya, Indonesia",
                            contact_info: str = None,
                            visible_signature: bool = True):
        """Async wrapper"""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.sign_pdf_sync,
            org_id, input_pdf_path, output_pdf_path, password,
            reason, location, contact_info, visible_signature
        )
    
    def sign_pdf(self, *args, **kwargs):
        return self.sign_pdf_sync(*args, **kwargs)