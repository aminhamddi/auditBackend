"""Module pour la gestion des WebSockets."""

from fastapi import WebSocket
from typing import List, Dict


class ConnectionManager:
    """Gère les connexions WebSocket par usine (plant)."""

    def __init__(self):
        # Dictionnaire mappant le nom de l'usine à une liste de WebSockets
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, plant: str):
        """Accepte une nouvelle connexion pour une usine spécifique."""
        await websocket.accept()
        if plant not in self.active_connections:
            self.active_connections[plant] = []
        self.active_connections[plant].append(websocket)
        print(f"WebSocket connecté : {plant}")

    def disconnect(self, websocket: WebSocket, plant: str):
        """Supprime une connexion d'une usine."""
        if plant in self.active_connections:
            if websocket in self.active_connections[plant]:
                self.active_connections[plant].remove(websocket)
            if not self.active_connections[plant]:
                del self.active_connections[plant]
        print(f"WebSocket déconnecté : {plant}")

    async def broadcast_to_plant(self, message: dict, plant: str):
        """Envoie un message JSON à tous les clients connectés à une usine, ainsi qu'aux clients 'ALL'."""
        # 1. Envoyer aux clients de l'usine spécifique
        if plant in self.active_connections:
            for connection in self.active_connections[plant]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass

        # 2. Envoyer aux clients qui écoutent 'ALL' (ex: Dashboard global)
        if "ALL" in self.active_connections:
            for connection in self.active_connections["ALL"]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass


manager = ConnectionManager()
