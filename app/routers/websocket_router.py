"""Routes pour les WebSockets."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
import json
from app.websocket import manager
from jose import jwt, JWTError
from app.config import settings
from app.database import SessionLocal
from app.models.user import User

router = APIRouter(prefix="/ws", tags=["WebSocket"])


@router.websocket("/{plant}")
async def websocket_endpoint(websocket: WebSocket, plant: str):
    """Point de terminaison WebSocket par usine.

    Accepte soit un nom d'usine, soit un token JWT comme paramètre de chemin.
    Si c'est un token, on extrait l'utilisateur pour déterminer sa visibilité (ALL ou usine spécifique).
    """
    actual_plant = plant

    # Tentative d'identification via JWT
    if plant.count(".") == 2:
        db = SessionLocal()
        try:
            payload = jwt.decode(
                plant, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
            )
            email = payload.get("sub")
            if email:
                user = db.query(User).filter(User.email == email).first()
                if user:
                    # Les admins et managers voient tout (Dashboard global)
                    if user.role in ["admin", "manager"]:
                        actual_plant = "ALL"
                    else:
                        actual_plant = user.plant
                    print(
                        f"WS: Authentifié {user.email} (Role: {user.role}, Plant: {actual_plant})"
                    )
        except (JWTError, Exception) as e:
            print(f"WS Error: Identification échouée ({e})")
        finally:
            db.close()

    await manager.connect(websocket, actual_plant)

    try:
        while True:
            # Maintenir la connexion ouverte
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                if message.get("type") == "PING":
                    await websocket.send_json({"type": "PONG"})
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket, actual_plant)
