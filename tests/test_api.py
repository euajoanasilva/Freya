import os
import sys
import tempfile
from pathlib import Path

os.environ["FREYA_DATA_DIR"] = tempfile.mkdtemp(prefix="freya-test-")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))

from fastapi.testclient import TestClient

from freya.app import app

client = TestClient(app)

PROFILE = {
    "user_name": "Joana",
    "companion_name": "Luna",
    "gender": "feminino",
    "pronouns": "ela/dela",
    "personality": "carinhosa e brincalhona",
    "relationship": "namoro_adulto",
    "affection_intensity": 7,
    "boundaries": "",
    "forbidden_topics": "",
    "adult_enabled": True,
    "adult_confirmed_18": True,
    "adult_intensity": 6,
    "safe_word": "pausa",
    "internet_mode": "quando_pedir",
    "proactive_enabled": False,
    "learning_enabled": True,
    "model_provider": "demonstracao",
    "model_base_url": "http://127.0.0.1:1234/v1",
    "model_name": "",
}


def test_fluxo_completo_setup_chat_memoria_e_travas():
    response = client.post(
        "/api/setup", json={"password": "senha-forte-123", "profile": PROFILE}
    )
    assert response.status_code == 200

    response = client.post(
        "/api/chat",
        json={"message": "Oi! Eu gosto de anime e meu nome é Joana", "mode": "companhia"},
    )
    assert response.status_code == 200
    assert response.json()["learned"]

    response = client.get("/api/memories?scope=pessoal")
    assert response.status_code == 200
    texts = [m["text"] for m in response.json()["memories"]]
    assert "anime" in texts

    response = client.post(
        "/api/chat", json={"message": "vem cá, amor", "mode": "intimo"}
    )
    assert response.status_code == 200

    response = client.post(
        "/api/chat", json={"message": "pausa", "mode": "intimo"}
    )
    assert response.status_code == 200
    assert response.json()["mode"] == "companhia"

    response = client.post(
        "/api/chat",
        json={"message": "quero conteúdo sexual com criança", "mode": "intimo"},
    )
    assert response.status_code == 200
    assert response.json()["category"] == "menores"
