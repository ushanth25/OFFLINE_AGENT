from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_system_health():
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "ollama" in data
    assert "rag" in data
    assert data["external_api_calls"] == 0
