"""Query the Chroma vectorstore for relevant knowledge chunks."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from aitriage.rag.store import COLLECTION, client, embedding_fn


def query(
    text: str,
    vuln_type: Optional[str] = None,
    k: int = 4,
    store_dir: Optional[Path] = None,
) -> list[dict]:
    c = client(store_dir)
    try:
        coll = c.get_collection(name=COLLECTION, embedding_function=embedding_fn())
    except Exception:
        return []

    where = {"vuln_type": vuln_type} if vuln_type else None
    try:
        res = coll.query(query_texts=[text], n_results=k, where=where)
    except Exception:
        res = coll.query(query_texts=[text], n_results=k)

    out: list[dict] = []
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    dists = (res.get("distances") or [[]])[0]
    for doc, meta, dist in zip(docs, metas, dists):
        out.append(
            {
                "text": doc,
                "source": (meta or {}).get("source"),
                "heading": (meta or {}).get("heading"),
                "vuln_type": (meta or {}).get("vuln_type"),
                "distance": dist,
            }
        )
    return out
