# services/pdf_verification.py - COMPLETE WORKING VERSION
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign.validation import async_validate_pdf_signature
from pyhanko.sign.validation.pdf_embedded import EmbeddedPdfSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography import x509 as crypto_x509
from datetime import datetime, timezone
import asyncio
import logging
import sys
import os
import re
import hashlib

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

logger = logging.getLogger(__name__)

class PDFVerificationService:
    """Service untuk verifikasi digital signature pada PDF"""
    
    async def verify_pdf_async(self, pdf_path: str, detailed: bool = True):
        """Verify digital signature"""
        logger.info(f"Verifying PDF: {pdf_path}")
        
        try:
            with open(pdf_path, 'rb') as f:
                r = PdfFileReader(f, strict=False)
                results = []
                
                try:
                    if '/AcroForm' not in r.root:
                        return {'valid': False, 'error': 'No AcroForm', 'has_signature': False}
                    
                    acro_form = r.root['/AcroForm']
                    if '/Fields' not in acro_form:
                        return {'valid': False, 'error': 'No fields', 'has_signature': False}
                    
                    fields = acro_form['/Fields']
                    sig_count = 0
                    
                    for field_ref in fields:
                        field = field_ref.get_object() if hasattr(field_ref, 'get_object') else field_ref
                        
                        if field.get('/FT') == '/Sig' and '/V' in field:
                            sig_count += 1
                            field_name = str(field.get('/T', f'Signature{sig_count}'))
                            
                            try:
                                embedded_sig = EmbeddedPdfSignature(
                                    reader=r,
                                    sig_field=field,
                                    fq_name=field_name
                                )
                                
                                validation_result = await async_validate_pdf_signature(
                                    embedded_sig,
                                    signer_validation_context=None,
                                    skip_diff=True
                                )
                                
                                signer_cert = validation_result.signing_cert
                                cert_info = self._extract_certificate_info(signer_cert)
                                
                                from pyhanko.sign.validation import SignatureCoverageLevel
                                coverage = validation_result.coverage
                                
                                document_intact = (
                                    coverage == SignatureCoverageLevel.ENTIRE_FILE or
                                    coverage == SignatureCoverageLevel.ENTIRE_REVISION
                                )
                                
                                is_valid = validation_result.intact and document_intact
                                
                                sig_value = field['/V']
                                sig_obj = sig_value.get_object() if hasattr(sig_value, 'get_object') else sig_value
                                
                                reason = str(sig_obj.get('/Reason', '')) if '/Reason' in sig_obj else None
                                location = str(sig_obj.get('/Location', '')) if '/Location' in sig_obj else None
                                
                                signing_time = None
                                if hasattr(embedded_sig, 'self_reported_timestamp'):
                                    signing_time = embedded_sig.self_reported_timestamp
                                
                                sig_result = {
                                    'field_name': field_name,
                                    'valid': is_valid,
                                    'intact': validation_result.intact,
                                    'trusted': validation_result.valid,
                                    'document_intact': document_intact,
                                    'coverage_level': str(coverage),
                                    'signer_info': cert_info,
                                    'signing_time': signing_time.isoformat() if signing_time else None,
                                    'timestamp_valid': validation_result.timestamp_validity is not None,
                                    'reason': reason,
                                    'location': location
                                }
                                
                                if detailed:
                                    sig_result['certificate_details'] = self._get_detailed_cert_info(signer_cert)
                                
                                results.append(sig_result)
                                
                            except Exception as e:
                                logger.error(f"Error validating {field_name}: {e}", exc_info=True)
                                results.append({
                                    'field_name': field_name,
                                    'valid': False,
                                    'error': str(e),
                                    'signer_info': {
                                        'common_name': 'Unknown',
                                        'organization': 'Unknown',
                                        'email': 'Unknown',
                                        'serial_number': 'N/A',
                                        'valid_from': 'N/A',
                                        'valid_until': 'N/A',
                                        'is_expired': False
                                    }
                                })
                    
                    if not results:
                        return {'valid': False, 'error': 'No signatures', 'has_signature': False}
                    
                    all_valid = all(r.get('valid', False) for r in results)
                    
                    return {
                        'has_signature': True,
                        'all_signatures_valid': all_valid,
                        'signature_count': len(results),
                        'signatures': results,
                        'verified_at': datetime.now(timezone.utc).isoformat()
                    }
                    
                except Exception as e:
                    logger.error(f"Error reading PDF: {e}", exc_info=True)
                    return {'valid': False, 'error': str(e), 'has_signature': False}
                
        except Exception as e:
            logger.error(f"Error opening PDF: {e}", exc_info=True)
            return {'valid': False, 'error': str(e), 'has_signature': False}
    
    def verify_pdf(self, pdf_path: str, detailed: bool = True):
        return asyncio.run(self.verify_pdf_async(pdf_path, detailed))
    
    def _extract_certificate_info(self, certificate):
        """Extract certificate info"""
        subject_cn = subject_org = subject_email = None
        
        try:
            subject = certificate.subject
            
            if hasattr(subject, 'chosen'):
                for rdn in subject.chosen:
                    for attr in rdn:
                        attr_type = attr['type'].dotted
                        attr_value = attr['value'].native
                        
                        if attr_type == '2.5.4.3':
                            subject_cn = attr_value
                        elif attr_type == '2.5.4.10':
                            subject_org = attr_value
                        elif attr_type == '1.2.840.113549.1.9.1':
                            subject_email = attr_value
            
        except Exception as e:
            logger.error(f"Error extracting subject: {e}")
        
        try:
            valid_from = certificate.not_valid_before
            valid_until = certificate.not_valid_after
            
            if valid_from.tzinfo is None:
                valid_from = valid_from.replace(tzinfo=timezone.utc)
            if valid_until.tzinfo is None:
                valid_until = valid_until.replace(tzinfo=timezone.utc)
            
            is_expired = datetime.now(timezone.utc) > valid_until
        except:
            valid_from = None
            valid_until = None
            is_expired = False
        
        return {
            'common_name': subject_cn or 'Unknown',
            'organization': subject_org or 'Unknown',
            'email': subject_email or 'Unknown',
            'serial_number': str(certificate.serial_number) if hasattr(certificate, 'serial_number') else 'N/A',
            'valid_from': valid_from.isoformat() if valid_from else 'N/A',
            'valid_until': valid_until.isoformat() if valid_until else 'N/A',
            'is_expired': is_expired
        }
    
    def _get_detailed_cert_info(self, certificate):
        """Get detailed cert info"""
        try:
            subject_dict = {}
            issuer_dict = {}
            
            # Parse subject
            if hasattr(certificate.subject, 'chosen'):
                for rdn in certificate.subject.chosen:
                    for attr in rdn:
                        oid = attr['type'].dotted
                        value = attr['value'].native
                        
                        oid_map = {
                            '2.5.4.3': 'Common Name',
                            '2.5.4.10': 'Organization',
                            '2.5.4.6': 'Country',
                            '1.2.840.113549.1.9.1': 'Email Address'
                        }
                        
                        key = oid_map.get(oid, oid)
                        subject_dict[key] = value
            
            # Parse issuer
            if hasattr(certificate.issuer, 'chosen'):
                for rdn in certificate.issuer.chosen:
                    for attr in rdn:
                        oid = attr['type'].dotted
                        value = attr['value'].native
                        
                        oid_map = {
                            '2.5.4.3': 'Common Name',
                            '2.5.4.10': 'Organization',
                            '2.5.4.6': 'Country',
                            '1.2.840.113549.1.9.1': 'Email Address'
                        }
                        
                        key = oid_map.get(oid, oid)
                        issuer_dict[key] = value
            
            # Version
            try:
                version = str(certificate.version.native) if hasattr(certificate.version, 'native') else 'v3'
            except:
                version = 'v3'
            
            # Signature algorithm
            try:
                if hasattr(certificate, 'signature_algo'):
                    sig_algo = certificate.signature_algo
                    algorithm_name = sig_algo.native if hasattr(sig_algo, 'native') else 'sha256WithRSAEncryption'
                else:
                    algorithm_name = 'sha256WithRSAEncryption'
            except:
                algorithm_name = 'sha256WithRSAEncryption'
            
            # Fingerprints
            try:
                if hasattr(certificate, 'dump'):
                    cert_der = certificate.dump()
                    crypto_cert = crypto_x509.load_der_x509_certificate(cert_der)
                    fp_sha256 = crypto_cert.fingerprint(hashes.SHA256()).hex()
                    fp_sha1 = crypto_cert.fingerprint(hashes.SHA1()).hex()
                else:
                    cert_bytes = certificate.public_bytes(serialization.Encoding.DER)
                    fp_sha256 = hashlib.sha256(cert_bytes).hexdigest()
                    fp_sha1 = hashlib.sha1(cert_bytes).hexdigest()
            except:
                fp_sha256 = 'N/A'
                fp_sha1 = 'N/A'
            
            # Validity
            try:
                valid_from_str = certificate.not_valid_before.isoformat()
                valid_until_str = certificate.not_valid_after.isoformat()
            except:
                valid_from_str = 'N/A'
                valid_until_str = 'N/A'
            
            # Self-signed
            is_self_signed = str(certificate.issuer) == str(certificate.subject)
            
            return {
                'subject': subject_dict,
                'issuer': issuer_dict,
                'serial_number': str(certificate.serial_number) if hasattr(certificate, 'serial_number') else 'N/A',
                'version': version,
                'signature_algorithm': algorithm_name,
                'valid_from': valid_from_str,
                'valid_until': valid_until_str,
                'fingerprint_sha256': fp_sha256,
                'fingerprint_sha1': fp_sha1,
                'is_self_signed': is_self_signed
            }
            
        except Exception as e:
            logger.error(f"Error in detailed cert info: {e}")
            return {
                'subject': {},
                'issuer': {},
                'serial_number': 'N/A',
                'version': 'Unknown',
                'signature_algorithm': 'Unknown',
                'valid_from': 'N/A',
                'valid_until': 'N/A',
                'fingerprint_sha256': 'N/A',
                'fingerprint_sha1': 'N/A',
                'is_self_signed': False
            }
    
    def quick_verify(self, pdf_path: str):
        result = asyncio.run(self.verify_pdf_async(pdf_path, detailed=False))
        return result.get('all_signatures_valid', False)