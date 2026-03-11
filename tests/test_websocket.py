import pytest
import json
from fastapi.testclient import TestClient
from app.main import app
from app.websocket import manager


def test_websocket_connection():
    """Test connexion WebSocket et PING/PONG."""
    client = TestClient(app)

    with client.websocket_connect("/ws/PlantA") as websocket:
        # Envoyer PING
        websocket.send_json({"type": "PING"})

        # Recevoir PONG
        data = websocket.receive_json()
        assert data["type"] == "PONG"


@pytest.mark.asyncio
async def test_audit_finalized_broadcast():
    """Test broadcast audit finalisé."""
    client = TestClient(app)

    with client.websocket_connect("/ws/PlantA") as websocket:
        # Simuler un broadcast depuis le backend
        test_data = {
            "type": "AUDIT_FINALIZED",
            "data": {"audit_id": 123, "score": 85.5, "plant": "PlantA"},
        }

        await manager.broadcast_to_plant(test_data, "PlantA")

        # Recevoir le message
        received = websocket.receive_json()
        assert received["type"] == "AUDIT_FINALIZED"
        assert received["data"]["audit_id"] == 123
        assert received["data"]["plant"] == "PlantA"
