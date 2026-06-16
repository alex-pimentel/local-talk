"""
Local Talk API tests.

Usage:
    pytest tests/ -v                          # fast tests (no Ollama)
    pytest tests/ -v -m integration           # tests with Ollama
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


# ── fast tests (always run) ──────────────────────────────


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


def test_languages():
    r = client.get("/api/languages")
    assert r.status_code == 200
    data = r.json()
    assert "languages" in data
    assert len(data["languages"]) > 0


def test_tts_empty_args():
    r = client.post("/api/tts", params={"text": ""})
    assert r.status_code == 500


# ── integration tests (need Ollama) ──────────────────


@pytest.mark.integration
@pytest.mark.skipif(not ollama_ready(), reason="Ollama with no models")
def test_chat_empty_message():
    r = client.post("/api/chat", json={"message": "", "history": [], "model": ""})
    assert r.status_code == 200
    for line in r.iter_lines():
        if "event: done" in line:
            break
    else:
        pytest.fail("stream ended without event: done")


@pytest.mark.integration
@pytest.mark.skipif(not ollama_ready(), reason="Ollama with no models")
def test_benchmark():
    r = client.post("/api/benchmark", json={"questions": ["say hi"], "model": "", "voice": ""})
    assert r.status_code == 200
    data = r.json()
    assert "results" in data
    assert len(data["results"]) == 1
    assert "tokens_per_second" in data["results"][0]


@pytest.mark.integration
@pytest.mark.skipif(not ollama_ready(), reason="Ollama with no models")
def test_chat_with_language():
    r = client.post(
        "/api/chat",
        json={"message": "Hello", "history": [], "model": "", "voice": "", "language": "portuguese"},
    )
    assert r.status_code == 200
    for line in r.iter_lines():
        if "event: done" in line:
            break
    else:
        pytest.fail("stream ended without event: done")
