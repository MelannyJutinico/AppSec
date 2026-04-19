"""(Re)build the Chroma vectorstore from rag_docs/ markdown files."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from langchain_text_splitters import MarkdownHeaderTextSplitter

from aitriage.rag.store import COLLECTION, client, embedding_fn

_HEADERS = [("#", "h1"), ("##", "h2"), ("###", "h3")]
_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=_HEADERS, strip_headers=False)


def _infer_vuln_type(path: Path, text: str) -> str:
    name = path.stem.lower()
    hay = (name + "\n" + text[:500]).lower()
    if "sqli" in name or "sql injection" in hay or "cwe-89" in hay:
        return "SQL Injection"
    if "ssrf" in name or "server-side request forgery" in hay or "cwe-918" in hay:
        return "SSRF"
    if "cmdi" in name or "command injection" in hay or "cwe-78" in hay:
        return "Command Injection"
    return ""


def _chunk_markdown(text: str) -> list[tuple[str, str]]:
    docs = _splitter.split_text(text)
    chunks: list[tuple[str, str]] = []
    for d in docs:
        meta = d.metadata or {}
        heading = meta.get("h3") or meta.get("h2") or meta.get("h1") or "doc"
        body = d.page_content.strip()
        if body:
            chunks.append((heading, body))
    if not chunks:
        first_line = next((ln for ln in text.splitlines() if ln.strip()), "doc")
        chunks.append((first_line.strip("# ").strip() or "doc", text.strip()))
    return chunks


def ingest(
    docs_dir: Optional[Path] = None,
    store_dir: Optional[Path] = None,
    reset: bool = True,
) -> int:
    from aitriage.config import Settings

    settings = Settings.load()
    docs_dir = docs_dir or settings.rag_docs_path
    store_dir = store_dir or settings.rag_store_path

    c = client(store_dir)
    if reset:
        try:
            c.delete_collection(COLLECTION)
        except Exception:
            pass

    coll = c.get_or_create_collection(name=COLLECTION, embedding_function=embedding_fn())

    if not docs_dir.exists():
        return 0

    ids: list[str] = []
    docs: list[str] = []
    metas: list[dict] = []
    for md in sorted(docs_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        vuln_type = _infer_vuln_type(md, text)
        for idx, (heading, body) in enumerate(_chunk_markdown(text)):
            ids.append(f"{md.stem}__{idx}")
            docs.append(body)
            metas.append({"source": md.name, "heading": heading, "vuln_type": vuln_type})

    if ids:
        coll.add(ids=ids, documents=docs, metadatas=metas)
    return len(ids)
