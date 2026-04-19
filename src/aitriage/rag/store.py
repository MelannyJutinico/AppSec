"""Chroma persistent client + embedding function factory."""
from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Optional

COLLECTION = "owasp_knowledge"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

_client_cache: dict[str, object] = {}
_cache_lock = Lock()


def default_store_path() -> Path:
    from aitriage.config import Settings

    return Settings.load().rag_store_path


def client(path: Optional[Path] = None):
    """Return a cached Chroma PersistentClient for ``path``.

    Why: chromadb's Rust bindings misbehave when a PersistentClient is
    instantiated from a worker thread (LangGraph dispatches nodes via a
    thread pool). Caching forces initialisation once — callers should warm
    the cache from the main thread before fan-out.
    """
    import chromadb

    store = path or default_store_path()
    store.mkdir(parents=True, exist_ok=True)
    key = str(store.resolve())

    with _cache_lock:
        cached = _client_cache.get(key)
        if cached is None:
            cached = chromadb.PersistentClient(path=key)
            _client_cache[key] = cached
        return cached


def embedding_fn():
    from chromadb.utils import embedding_functions

    return embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
