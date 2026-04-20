"""Chroma persistent client + embedding function factory."""
from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Optional

COLLECTION = "owasp_knowledge"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

_client_cache: dict[str, object] = {}
_cache_lock = Lock()

_embedding_fn_cache: list[object] = []
_embedding_lock = Lock()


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
    """Return a cached SentenceTransformer embedding function.

    Why: the SentenceTransformer model is ~90MB and emits noisy load logs on
    every instantiation. One call per finding × 6 findings = 6 reloads. Cache
    once; callers should warm it from the main thread before fan-out.
    """
    from chromadb.utils import embedding_functions

    with _embedding_lock:
        if not _embedding_fn_cache:
            _embedding_fn_cache.append(
                embedding_functions.SentenceTransformerEmbeddingFunction(
                    model_name=EMBEDDING_MODEL
                )
            )
        return _embedding_fn_cache[0]
