from __future__ import annotations

import html
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable

from tools.utils import stable_id


EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")
URL_RE = re.compile(r"https?://\S+")
WHITESPACE_RE = re.compile(r"\s+")


@dataclass(slots=True)
class Document:
    id: str
    title: str
    text: str
    source: str = "unknown"
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Chunk:
    id: str
    document_id: str
    title: str
    text: str
    source: str
    tags: list[str]
    ordinal: int
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def clean_text(text: str, *, mask_pii: bool = True) -> str:
    value = html.unescape(str(text)).replace("\x00", " ")
    value = URL_RE.sub("[URL]", value)
    if mask_pii:
        value = EMAIL_RE.sub("[EMAIL]", value)
        value = PHONE_RE.sub("[PHONE]", value)
    return WHITESPACE_RE.sub(" ", value).strip()


def to_document(record: dict[str, Any], *, mask_pii: bool = True) -> Document:
    text = clean_text(record.get("text", ""), mask_pii=mask_pii)
    if not text:
        raise ValueError("A document must contain non-empty text")
    title = clean_text(record.get("title", "Untitled"), mask_pii=mask_pii)
    source = clean_text(record.get("source", "unknown"), mask_pii=mask_pii)
    document_id = str(record.get("id") or stable_id(source, title, text, prefix="doc_"))
    raw_tags = record.get("tags", [])
    tags = [clean_text(str(tag), mask_pii=mask_pii).lower() for tag in raw_tags]
    metadata = record.get("metadata", {})
    if not isinstance(metadata, dict):
        metadata = {"raw_metadata": str(metadata)}
    return Document(document_id, title, text, source, sorted(set(tags)), metadata)


def chunk_document(document: Document, *, chunk_words: int = 120, overlap_words: int = 20) -> list[Chunk]:
    if chunk_words < 10:
        raise ValueError("chunk_words must be at least 10")
    if overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("overlap_words must be between 0 and chunk_words - 1")
    words = document.text.split()
    step = chunk_words - overlap_words
    chunks: list[Chunk] = []
    for ordinal, start in enumerate(range(0, len(words), step)):
        text = " ".join(words[start : start + chunk_words])
        if not text:
            continue
        chunk_id = stable_id(document.id, ordinal, text, prefix="chunk_")
        chunks.append(
            Chunk(
                id=chunk_id,
                document_id=document.id,
                title=document.title,
                text=text,
                source=document.source,
                tags=document.tags,
                ordinal=ordinal,
                metadata=document.metadata,
            )
        )
        if start + chunk_words >= len(words):
            break
    return chunks


def preprocess_records(
    records: Iterable[dict[str, Any]],
    *,
    mask_pii: bool = True,
    chunk_words: int = 120,
    overlap_words: int = 20,
) -> list[Chunk]:
    seen: set[str] = set()
    output: list[Chunk] = []
    for record in records:
        document = to_document(record, mask_pii=mask_pii)
        fingerprint = stable_id(document.source, document.title, document.text)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        output.extend(
            chunk_document(document, chunk_words=chunk_words, overlap_words=overlap_words)
        )
    return output

