# main.py - COMPLETE VERSION WITH FIXES
from fastapi import FastAPI, File, UploadFile, HTTPException, Form, Request
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from bson import ObjectId
from contextlib import asynccontextmanager
import os
import sys
import shutil
from pathlib import Path
import time
import logging

# Add current directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from config import config
from database import db
from services.organization_service import OrganizationService
from services.pdf_signing import PDFSigningService
from services.pdf_verification import PDFVerificationService

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create directories
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs(config.SIGNED_FOLDER, exist_ok=True)
os.makedirs('logs', exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('static/js', exist_ok=True)
os.makedirs('templates', exist_ok=True)

# Lifespan event handler (replaces on_event)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        db.connect()
        logger.info("Application started successfully")
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise
    
    yield
    
    # Shutdown
    db.close()
    logger.info("Application shutdown")

# Initialize FastAPI app
app = FastAPI(
    title="Secure Data Sharing - Digital Signature System",
    description="Sistem Digital Signature untuk PDF Documents",
    version="1.0.0",
    lifespan=lifespan
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Setup Jinja2 templates
templates = Jinja2Templates(directory="templates")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
org_service = OrganizationService()
signing_service = PDFSigningService()
verification_service = PDFVerificationService()

# Pydantic models
class OrganizationCreate(BaseModel):
    org_name: str
    email: EmailStr

class KeypairSetup(BaseModel):
    algorithm: str = "RSA"
    key_size: int = 2048
    password: Optional[str] = None
    country: str = "ID"

# ============================================================================
# WEB UI ROUTES
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/organizations-page", response_class=HTMLResponse)
async def organizations_page(request: Request):
    """Organizations management page"""
    return templates.TemplateResponse("organizations.html", {"request": request})

@app.get("/sign-page", response_class=HTMLResponse)
async def sign_page(request: Request):
    """PDF signing page"""
    return templates.TemplateResponse("sign.html", {"request": request})

@app.get("/verify-page", response_class=HTMLResponse)
async def verify_page(request: Request):
    """PDF verification page"""
    return templates.TemplateResponse("verify.html", {"request": request})

@app.get("/documents-page", response_class=HTMLResponse)
async def documents_page(request: Request):
    """Signed documents page"""
    return templates.TemplateResponse("documents.html", {"request": request})

# ============================================================================
# API ROUTES
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        db.db.command('ping')
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

@app.get("/api/debug/org/{org_id}")
async def debug_organization(org_id: str):
    """Debug endpoint to check organization status"""
    try:
        org = org_service.get_organization(ObjectId(org_id))
        
        if not org:
            return {"error": "Organization not found"}
        
        has_keypair = db.db.key_pairs.find_one({'org_id': ObjectId(org_id)})
        has_cert = db.db.certificates.find_one({'org_id': ObjectId(org_id)})
        
        return {
            "organization": org,
            "has_keypair_in_db": has_keypair is not None,
            "has_certificate_in_db": has_cert is not None,
            "keypair_count": db.db.key_pairs.count_documents({'org_id': ObjectId(org_id)}),
            "certificate_count": db.db.certificates.count_documents({'org_id': ObjectId(org_id)})
        }
    except Exception as e:
        return {"error": str(e)}

# Organization endpoints
@app.post("/api/organizations", status_code=201)
async def create_organization(org_data: OrganizationCreate):
    """Create new organization"""
    try:
        org_id = org_service.create_organization(
            org_name=org_data.org_name,
            email=org_data.email
        )
        return {
            "success": True,
            "message": "Organization berhasil dibuat",
            "org_id": str(org_id)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating organization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/organizations/{org_id}")
async def get_organization(org_id: str):
    """Get organization by ID"""
    try:
        org = org_service.get_organization(ObjectId(org_id))
        if not org:
            raise HTTPException(status_code=404, detail="Organization tidak ditemukan")
        return org
    except Exception as e:
        logger.error(f"Error getting organization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/organizations")
async def list_organizations():
    """List all organizations"""
    try:
        orgs = org_service.list_organizations()
        return {"organizations": orgs, "count": len(orgs)}
    except Exception as e:
        logger.error(f"Error listing organizations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/organizations/{org_id}/setup-keypair")
async def setup_keypair(org_id: str, setup_data: KeypairSetup):
    """Setup key pair dan certificate untuk organization"""
    try:
        result = org_service.setup_keypair_and_certificate(
            org_id=ObjectId(org_id),
            algorithm=setup_data.algorithm,
            key_size=setup_data.key_size,
            password=setup_data.password,
            country=setup_data.country
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error setting up keypair: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/sign-pdf")
async def sign_pdf(
    file: UploadFile = File(...),
    org_id: str = Form(...),
    password: str = Form(None),
    reason: str = Form("Document Approval"),
    location: str = Form("Surabaya, Indonesia"),
    visible_signature: str = Form("false")  # Changed to str
):
    """Sign PDF document - AUTO-GENERATES KEYPAIR IF NOT EXISTS"""
    temp_path = None
    output_path = None
    
    try:
        org_object_id = ObjectId(org_id)
        
        # Convert visible_signature string to boolean
        visible_sig_bool = visible_signature.lower() in ('true', '1', 'yes', 'on')
        
        # CHECK: Does organization exist?
        org = db.db.organizations.find_one({'_id': org_object_id})
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found")
        
        # CHECK: Does organization have keypair?
        existing_keypair = db.db.key_pairs.find_one({'org_id': org_object_id})
        
        if not existing_keypair:
            logger.info(f"No keypair found for org {org_id}, auto-generating...")
            
            try:
                result = org_service.setup_keypair_and_certificate(
                    org_id=org_object_id,
                    algorithm='RSA-2048',
                    password=password if password and password.strip() else None
                )
                logger.info(f"✓ Auto-generated keypair and certificate for {org['name']}")
            except Exception as e:
                logger.error(f"Failed to auto-generate keypair: {e}")
                raise HTTPException(
                    status_code=500, 
                    detail=f"Failed to generate keypair and certificate: {str(e)}"
                )
        
        # Validate file
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be PDF")
        
        # Save uploaded file
        timestamp = int(time.time())
        filename = f"{timestamp}_{file.filename}"
        temp_path = os.path.join(config.UPLOAD_FOLDER, filename)
        
        logger.info(f"File uploaded: {temp_path}")
        
        with open(temp_path, 'wb') as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Generate output path
        name, ext = os.path.splitext(file.filename)
        output_filename = f"{name}_signed_{timestamp}{ext}"
        output_path = os.path.join(config.SIGNED_FOLDER, output_filename)
        
        logger.info(f"Starting PDF signing process (visible: {visible_sig_bool})...")
        
        # Sign PDF
        result = await signing_service.sign_pdf_async(
            org_id=org_object_id,
            input_pdf_path=temp_path,
            output_pdf_path=output_path,
            password=password,
            reason=reason,
            location=location,
            visible_signature=visible_sig_bool
        )
        
        # Cleanup temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        logger.info(f"PDF signed successfully: {output_filename}")
        
        return {
            'success': True,
            'message': 'PDF signed successfully',
            'signed_filename': output_filename,
            **result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error signing PDF: {e}")
        
        # Cleanup on error
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        if output_path and os.path.exists(output_path):
            os.remove(output_path)
        
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/download-signed/{filename}")
async def download_signed_pdf(filename: str):
    """Download signed PDF"""
    file_path = os.path.join(config.SIGNED_FOLDER, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File tidak ditemukan")
    
    return FileResponse(
        path=file_path,
        media_type='application/pdf',
        filename=filename
    )

@app.post("/api/verify-pdf")
async def verify_pdf(
    file: UploadFile = File(...),
    detailed: bool = Form(True)
):
    """Verify digital signature pada PDF"""
    temp_path = None
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File harus berformat PDF")
        
        temp_path = os.path.join(config.UPLOAD_FOLDER, f"verify_{file.filename}")
        with open(temp_path, 'wb') as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Call ASYNC version
        result = await verification_service.verify_pdf_async(temp_path, detailed=detailed)
        
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying PDF: {e}")
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/signed-documents/{org_id}")
async def get_signed_documents(org_id: str):
    """Get list of signed documents untuk organization"""
    try:
        documents = list(db.db.signed_documents.find(
            {'org_id': ObjectId(org_id)}
        ).sort('signed_at', -1))
        
        for doc in documents:
            doc['_id'] = str(doc['_id'])
            doc['org_id'] = str(doc['org_id'])
            doc['certificate_id'] = str(doc['certificate_id'])
            doc['signed_at'] = doc['signed_at'].isoformat()
        
        return {
            "documents": documents,
            "count": len(documents)
        }
    except Exception as e:
        logger.error(f"Error getting signed documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=config.HOST,
        port=config.PORT,
        reload=True
    )