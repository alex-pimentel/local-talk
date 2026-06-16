"""
Testes da API Local Talk.

Uso:
    pytest tests/ -v                          # testes rápidos (sem Ollama)
    pytest tests/ -v -m integration           # testes com Ollama
    docker compose exec backend python -m pytest tests/ -v
"""

import pytest
from app.chat import _client
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def ollama_ready() -> bool:
    try:
        models = _client.list()
        return bool(models.get("models"))
    except Exception:
        return False


# ── testes rápidos (sempre rodam) ──────────────────────────────


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_models():
    r = client.get("/api/models")
    assert r.status_code == 200
    assert "models" in r.json()


def test_voices():
    r = client.get("/api/voices")
    assert r.status_code == 200
    data = r.json()
    assert "voices" in data
    assert len(data["voices"]) > 0


def test_tts_empty_args():
    r = client.get("/api/tts", params={"text": ""})
    assert r.status_code == 500


# ── testes de integração (precisam de Ollama) ──────────────────


@pytest.mark.integration
@pytest.mark.skipif(not ollama_ready(), reason="Ollama sem modelos")
def test_chat_empty_message():
    r = client.post("/api/chat", json={"message": "", "history": [], "model": ""})
    assert r.status_code == 200
    for line in r.iter_lines():
        if "event: done" in line:
            break
    else:
        pytest.fail("stream terminou sem event: done")


@pytest.mark.integration
@pytest.mark.skipif(not ollama_ready(), reason="Ollama sem modelos")
def test_benchmark():
    r = client.post("/api/benchmark", json={"questions": ["diga oi"], "model": "", "voice": ""})
    assert r.status_code == 200
    data = r.json()
    assert "results" in data
    assert len(data["results"]) == 1
    assert "tokens_per_second" in data["results"][0]
