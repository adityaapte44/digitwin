"""Embedding generation for RAG. Mirrors services/ai/adapter.py's mock/real
pattern so RAG works fully offline by default and upgrades transparently
when OPENAI_API_KEY is set — same reasoning as the AI adapter switch, see
docs/ARCHITECTURE.md.
"""
import hashlib
import math
import re
from abc import ABC, abstractmethod

from digitwin.config import get_settings

EMBEDDING_DIM = 1536

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class Embedder(ABC):
    @abstractmethod
    async def embed(self, text: str) -> list[float]: ...


class MockEmbedder(Embedder):
    """Deterministic bag-of-words embedding via the "hashing trick": each
    token increments a dimension chosen by hash(token) % EMBEDDING_DIM
    (sign from another hash bit), then L2-normalized. This is lexical, not
    semantic — it has no notion of synonyms or meaning — but two chunks
    sharing vocabulary genuinely do get higher cosine similarity than
    unrelated chunks, which is enough for keyword-driven RAG retrieval to
    work meaningfully with zero cost and no network call. Swapping in
    OpenAIEmbedder (OPENAI_API_KEY set) gets real semantic embeddings
    without any caller-side change, same as the AI adapter.
    """

    async def embed(self, text: str) -> list[float]:
        vec = [0.0] * EMBEDDING_DIM
        for token in _TOKEN_RE.findall(text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[index] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class OpenAIEmbedder(Embedder):
    def __init__(self) -> None:
        from openai import AsyncOpenAI

        settings = get_settings()
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def embed(self, text: str) -> list[float]:
        response = await self._client.embeddings.create(model="text-embedding-3-small", input=text)
        return list(response.data[0].embedding)


def get_embedder() -> Embedder:
    settings = get_settings()
    if settings.openai_api_key:
        return OpenAIEmbedder()
    return MockEmbedder()
