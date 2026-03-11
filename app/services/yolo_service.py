"""Service YOLO inference."""
from ultralytics import YOLO
from pathlib import Path
import cv2
import numpy as np
from typing import List, Dict

# Load model at startup
MODEL_PATH = Path("models/best.pt")
model = YOLO(str(MODEL_PATH)) if MODEL_PATH.exists() else None

# Classes mapping
CLASSES = {
    0: "Scanner", 1: "Table_decoupe", 2: "Guide_fil", 3: "Presse",
    4: "Outils_manuels", 5: "Machine_propre", 6: "Machine_sale",
    7: "Zone_securite_ok", 8: "Zone_securite_manquante", 9: "Dechets_sol",
    10: "Outils_eparpilles", 11: "Documents_affiches", 12: "Panneau_OEE",
    13: "Extincteur", 14: "Fuite_huile", 15: "Cable_abime",
    16: "Surface_endommagee", 17: "Equipement_manquant",
    18: "Obstacle_passage", 19: "Marquage_sol_efface"
}


def detect_objects(image_path: str, conf_threshold: float = 0.25) -> Dict:
    """
    Détection objets sur image.
    
    Returns:
        {
            "detections": [
                {
                    "class": "Scanner",
                    "confidence": 0.89,
                    "bbox": [x1, y1, x2, y2]
                },
                ...
            ],
            "stats": {
                "total_objects": 5,
                "machines": 2,
                "defauts": 1,
                "zones_securite": 1
            },
            "score_auto": 4  # Note automatique 0-5
        }
    """
    if not model:
        return {"error": "Model not loaded"}
    
    # Inference
    results = model.predict(
        source=image_path,
        conf=conf_threshold,
        verbose=False
    )
    
    detections = []
    for result in results:
        boxes = result.boxes
        for box in boxes:
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            
            detections.append({
                "class": CLASSES.get(cls_id, "Unknown"),
                "class_id": cls_id,
                "confidence": round(conf, 2),
                "bbox": [int(x1), int(y1), int(x2), int(y2)]
            })
    
    # Calculate stats
    stats = calculate_stats(detections)

    
    # Auto-score
    score = calculate_auto_score(detections)
    
    return {
        "detections": detections,
        "stats": stats,
        "score_auto": score,
        "image_size": result.orig_shape
    }

def calculate_stats(detections: List[Dict]) -> Dict:
    """Calculer statistiques détections."""
    stats = {
        "total_objects": len(detections),
        "machines": 0,
        "defauts": 0,
        "zones_securite": 0,
        "proprete": "unknown"
    }
    
    for det in detections:
        class_name = det["class"]
        
        # Machines
        if class_name in ["Scanner", "Table_decoupe", "Guide_fil", "Presse"]:
            stats["machines"] += 1
        
        # Défauts
        if class_name in ["Fuite_huile", "Cable_abime", "Surface_endommagee"]:
            stats["defauts"] += 1
        
        # Zones sécurité
        if "Zone_securite" in class_name:
            stats["zones_securite"] += 1
        
        # Propreté
        if class_name == "Machine_propre":
            stats["proprete"] = "clean"
        elif class_name == "Machine_sale":
            stats["proprete"] = "dirty"
    
    return stats

def calculate_auto_score(detections: List[Dict]) -> int:
    """
    Calculer note automatique 0-5 basée sur détections.
    
    Règles:
    - Machine_propre = +2
    - Zone_securite_ok = +1
    - Défauts (fuite, câble) = -2
    - Machine_sale = -1
    - Obstacles = -1
    """
    score = 3  # Base neutre
    
    for det in detections:
        class_name = det["class"]
        conf = det["confidence"]
        
        # Bonus
        if class_name == "Machine_propre" and conf > 0.7:
            score += 2
        if class_name == "Zone_securite_ok" and conf > 0.6:
            score += 1
        if class_name == "Documents_affiches" and conf > 0.7:
            score += 1
        
        # Malus
        if class_name == "Machine_sale" and conf > 0.6:
            score -= 1
        if class_name in ["Fuite_huile", "Cable_abime"] and conf > 0.5:
            score -= 2
        if class_name == "Dechets_sol" and conf > 0.6:
            score -= 1
        if class_name == "Obstacle_passage" and conf > 0.6:
            score -= 1
    
    # Clamp 0-5
    return max(0, min(5, score))