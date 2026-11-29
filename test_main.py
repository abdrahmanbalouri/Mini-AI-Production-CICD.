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
    """كتطفي Ollama فاش كانو الاختبارات باش ما يبقاش اتصال بالشبكة."""
    monkeypatch.setattr(main, "OLLAMA_URL", "")


async def fake_ollama(question):
    """كتقلد جواب Ollama بلا ما نستعملو الشبكة."""
    return "Ollama answer"


def ollama_handler(request):
    """كتقلد رد Ollama على HTTP."""
    return httpx.Response(200, json={"response": "Ollama answer"})


async def broken_ollama(question):
    """كتقلد Ollama اللي طايح باش نختبرو fallback."""
    raise httpx.ConnectError("down")


def test_health():
    """اختبار integration: health كيرجع ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_local():
    """اختبار integration: /ask كيرجع جواب محلي."""
    response = client.post("/ask", json={"question": "What is Python?"})
    assert response.status_code == 200
    assert "Python" in response.json()["answer"]


def test_ask_validation():
    """اختبار validation: سؤال قصير بزاف كيرجع 422."""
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
    """اختبار unit: الأجوبة المحلية كتخدم بلا Ollama."""
    assert expected in main.local_answer(question)


def test_ask_ollama(monkeypatch):
    """اختبار unit: ask_ollama كتقرا الجواب من HTTP."""
    monkeypatch.setattr(main, "OLLAMA_URL", "http://ollama")
    transport = httpx.MockTransport(ollama_handler)
    monkeypatch.setattr(
        main.httpx, "AsyncClient", partial(httpx.AsyncClient, transport=transport)
    )
    assert asyncio.run(main.ask_ollama("hello")) == "Ollama answer"


def test_ask_ollama_success(monkeypatch):
    """اختبار integration: /ask كيستعمل Ollama إلى كان متوفر."""
    monkeypatch.setattr(main, "OLLAMA_URL", "http://ollama")
    monkeypatch.setattr(main, "ask_ollama", fake_ollama)
    response = client.post("/ask", json={"question": "Test"})
    assert response.json() == {"answer": "Ollama answer"}


def test_ask_ollama_fallback(monkeypatch):
    """اختبار error handling: إلى طاح Ollama كنرجعو جواب محلي."""
    monkeypatch.setattr(main, "OLLAMA_URL", "http://ollama")
    monkeypatch.setattr(main, "ask_ollama", broken_ollama)
    response = client.post("/ask", json={"question": "hello"})
    assert response.status_code == 200
    assert "Salam" in response.json()["answer"]
