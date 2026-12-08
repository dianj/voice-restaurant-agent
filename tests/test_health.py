"""T25.S2: the Docker healthcheck and CI call /api/health. It answers without the model, checks the database read-only
and shows no internal addresses or paths."""
import json

from fastapi.testclient import TestClient

import server
from restaurant import config


def test_health_reports_the_database_the_model_and_voice():
    response = TestClient(server.app).get("/api/health")
    data = response.json()
    assert response.status_code == 200 and data["status"] == "ok"
    assert data["database"]["ok"] is True and data["database"]["restaurants"] > 0
    assert set(data["llm"]) == {"reachable", "model_available"} and data["model"]
    assert data["voice"] == {"stt": config.WHISPER_MODEL_SIZE, "tts": "edge-tts"}


def test_health_is_degraded_when_the_database_cannot_be_read(monkeypatch, tmp_path):
    missing = tmp_path / "nowhere" / "restaurant_agent.db"
    monkeypatch.setattr(config, "DB_PATH", str(missing))
    response = TestClient(server.app).get("/api/health")
    assert response.status_code == 503 and response.json()["status"] == "degraded"
    assert response.json()["database"] == {"ok": False, "restaurants": None}
    assert not missing.exists()                      # a health check never creates the database
    assert str(tmp_path) not in json.dumps(response.json())
