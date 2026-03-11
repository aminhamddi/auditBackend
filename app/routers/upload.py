"""Routes upload fichiers (photos)."""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from typing import List
import os
import uuid
from datetime import datetime
from app.models.user import User
from app.utils.auth import get_current_active_user

router = APIRouter(prefix="/api/upload", tags=["Upload"])

# Configuration
UPLOAD_DIR = "uploads/photos"
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_image(file: UploadFile) -> bool:
    """Valider qu'un fichier est une image acceptable."""
    # Vérifier extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False
    
    # Vérifier type MIME
    if not file.content_type.startswith("image/"):
        return False
    
    return True


@router.post("/photo")
async def upload_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user)
):
    """Upload une photo."""
    # Validation
    if not validate_image(file):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Lire le fichier
    contents = await file.read()
    
    # Vérifier taille
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size: {MAX_FILE_SIZE / (1024*1024)} MB"
        )
    
    # Générer nom unique
    ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{ext}"
    filepath = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Sauvegarder
    with open(filepath, "wb") as f:
        f.write(contents)
    
    # Retourner URL
    file_url = f"/uploads/photos/{unique_filename}"
    
    return {
        "filename": unique_filename,
        "url": file_url,
        "size": len(contents),
        "uploaded_at": datetime.utcnow().isoformat()
    }


@router.post("/photos")
async def upload_multiple_photos(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_active_user)
):
    """Upload plusieurs photos (max 3 par question)."""
    if len(files) > 3:
        raise HTTPException(
            status_code=400,
            detail="Maximum 3 photos par question"
        )
    
    uploaded = []
    
    for file in files:
        # Validation
        if not validate_image(file):
            continue  # Skip invalid files
        
        # Lire
        contents = await file.read()
        
        if len(contents) > MAX_FILE_SIZE:
            continue  # Skip too large
        
        # Générer nom
        ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{ext}"
        filepath = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Sauvegarder
        with open(filepath, "wb") as f:
            f.write(contents)
        
        uploaded.append({
            "filename": unique_filename,
            "url": f"/uploads/photos/{unique_filename}",
            "size": len(contents)
        })
    
    return {
        "uploaded": len(uploaded),
        "files": uploaded
    }