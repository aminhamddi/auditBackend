"""Routes YOLO inference."""
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from app.services.yolo_service import detect_objects
from app.models.user import User
from app.utils.auth import get_current_active_user
import os
import uuid

router = APIRouter(prefix="/api/yolo", tags=["YOLO"])

TEMP_DIR = "temp/yolo"
os.makedirs(TEMP_DIR, exist_ok=True)


@router.post("/detect")
async def yolo_detect(
    file: UploadFile = File(...),
    confidence: float = 0.25,
    current_user: User = Depends(get_current_active_user)
):
    """
    Détection objets YOLO sur image.
    
    Returns:
        {
            "detections": [...],
            "stats": {...},
            "score_auto": 4,
            "suggestions": [...]
        }
    """
    # Save temp file
    temp_filename = f"{uuid.uuid4()}.jpg"
    temp_path = os.path.join(TEMP_DIR, temp_filename)
    
    contents = await file.read()
    with open(temp_path, "wb") as f:
        f.write(contents)
    
    try:
        # YOLO inference
        result = detect_objects(temp_path, conf_threshold=confidence)
        
        # Generate suggestions
        suggestions = generate_suggestions(result["detections"])
        result["suggestions"] = suggestions
        
        return result
        
    finally:
        # Cleanup
        if os.path.exists(temp_path):
            os.remove(temp_path)


def generate_suggestions(detections):
    """Générer suggestions basées sur détections."""
    suggestions = []
    
    classes_detected = [d["class"] for d in detections]
    
    if "Machine_sale" in classes_detected:
        suggestions.append({
            "type": "warning",
            "message": "Machine sale détectée - Prévoir nettoyage",
            "action": "Planifier maintenance préventive"
        })
    
    if "Fuite_huile" in classes_detected:
        suggestions.append({
            "type": "critical",
            "message": "Fuite d'huile détectée - Action immédiate requise",
            "action": "Arrêter machine et réparer fuite"
        })
    
    if "Cable_abime" in classes_detected:
        suggestions.append({
            "type": "danger",
            "message": "Câble abîmé détecté - Risque électrique",
            "action": "Remplacer câble immédiatement"
        })
    
    if "Zone_securite_manquante" in classes_detected:
        suggestions.append({
            "type": "warning",
            "message": "Marquage sécurité manquant",
            "action": "Refaire marquage au sol"
        })
    
    if "Machine_propre" in classes_detected and "Zone_securite_ok" in classes_detected:
        suggestions.append({
            "type": "success",
            "message": "Machine en bon état - RAS",
            "action": "Continuer maintenance préventive"
        })
    
    return suggestions