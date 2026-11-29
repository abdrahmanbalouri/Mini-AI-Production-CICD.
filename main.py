"""Simple AI Agent API: FastAPI, optional Ollama, and a local fallback."""

import logging
import os

import httpx
from fastapi import FastAPI
from pydantic import BaseModel, Field

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("agent")

app = FastAPI(title="c", version="1.0.0")
OLLAMA_URL = os.getenv("OLLAMA_URL", "").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")


class AskRequest(BaseModel):
    """السؤال اللي كيجي من المستخدم، خاصو يكون بين 2 و 500 حرف."""

    question: str = Field(min_length=2, max_length=500)


class AskResponse(BaseModel):
    """الجواب اللي كيرجع للمستخدم."""

    answer: str


def local_answer(question: str) -> str:
    """كتجاوب محلياً بلا إنترنت إلى ما كانش Ollama."""
    words = set(question.lower().replace("?", " ").replace("!", " ").split())
    if words & {"hello", "hi", "salam", "salut"}:
        return "Salam! Ana agent c. Kifach n3awnek?"
    if words & {"name", "smiya", "ismek"}:
        return "Smiti c, agent sghir mbni b FastAPI."
    if words & {"python", "fastapi"}:
        return "Python lougha sahla, w FastAPI framework sri3 l'API."
    return f"Jawab local: {question.strip()}"


async def ask_ollama(question: str) -> str:
    """كتسول Ollama بشكل async وكتجيب الجواب ديالو."""
    payload = {"model": OLLAMA_MODEL, "prompt": question, "stream": False}
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(f"{OLLAMA_URL}/api/generate", json=payload)
        response.raise_for_status()
        return response.json()["response"].strip()


@app.get("/health")
async def health() -> dict[str, str]:
    """كتشاف واش الـ API خدامة."""
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
async def ask(body: AskRequest) -> AskResponse:
    """كتاخد سؤال، كتستعمل Ollama إلى كان، وإلا كترجع جواب محلي."""
    logger.info("Question received: %s", body.question)
    if OLLAMA_URL:
        try:
            return AskResponse(answer=await ask_ollama(body.question))
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            logger.warning("Ollama failed, using local answer: %s", exc)
    return AskResponse(answer=local_answer(body.question))
