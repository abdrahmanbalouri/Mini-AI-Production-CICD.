"""Unit and integration tests for the AI agent API."""

import asyncio
from functools import partial

import httpx
import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def no_ollama(monkeypatch):
    """Disable Ollama during tests to avoid network calls."""
    monkeypatch.setattr(main, "OLLAMA_URL", "")


async def fake_ollama(question):
    """Return a fake Ollama answer without using the network."""
    return "Ollama answer"


def ollama_handler(request):
    """Return a fake Ollama HTTP response."""
    return httpx.Response(200, json={"response": "Ollama answer"})


async def broken_ollama(question):
    """Simulate a failing Ollama service to test the fallback."""
    raise httpx.ConnectError("down")


def test_health():
    """Integration test: /health returns ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_local():
    """Integration test: /ask returns a local answer."""
    response = client.post("/ask", json={"question": "What is Python?"})
    assert response.status_code == 200
    assert "Python" in response.json()["answer"]


def test_ask_validation():
    """Validation test: a too-short question returns 422."""
    response = client.post("/ask", json={"question": "x"})
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("hello", "Salam"),
        ("what is your name", "Smiti"),
        ("what is python", "Python"),
        ("something else", "Jawab local"),
    ],
)
def test_local_answer(question, expected):
    """Unit test: local answers work without Ollama."""
    assert expected in main.local_answer(question)


def test_ask_ollama(monkeypatch):
    """Unit test: ask_ollama reads the answer over HTTP."""
    monkeypatch.setattr(main, "OLLAMA_URL", "http://ollama")
    transport = httpx.MockTransport(ollama_handler)
    monkeypatch.setattr(
        main.httpx, "AsyncClient", partial(httpx.AsyncClient, transport=transport)
    )
    assert asyncio.run(main.ask_ollama("hello")) == "Ollama answer"


def test_ask_ollama_success(monkeypatch):
    """Integration test: /ask uses Ollama when it is available."""
    monkeypatch.setattr(main, "OLLAMA_URL", "http://ollama")
    monkeypatch.setattr(main, "ask_ollama", fake_ollama)
    response = client.post("/ask", json={"question": "Test"})
    assert response.json() == {"answer": "Ollama answer"}


def test_ask_ollama_fallback(monkeypatch):
    """Error-handling test: a failing Ollama falls back to a local answer."""
    monkeypatch.setattr(main, "OLLAMA_URL", "http://ollama")
    monkeypatch.setattr(main, "ask_ollama", broken_ollama)
    response = client.post("/ask", json={"question": "hello"})
    assert response.status_code == 200
    assert "Salam" in response.json()["answer"]
