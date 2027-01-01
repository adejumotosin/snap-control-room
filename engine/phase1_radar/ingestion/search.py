from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from phase1_radar.ingestion.embeddings import Embedder, cosine_similarity, make_embedder
from tools.utils import read_jsonl, write_json


def _manifest_for(index_path: Path) -> dict[str, Any] | None:
    manifest_path = index_path.with_name("ingestion_manifest.json")
    if not manifest_path.is_file():
        return None
    value = json.loads(manifest_path.read_text(encoding="utf-8"))
    return value if isinstance(value, dict) else None


def _query_embedder(index_path: Path, dimension: int, embedder: Embedder | None) -> Embedder:
    """Use the same embedder that built the index.

    Queries used to be embedded with the hashing embedder no matter how the
    index was built, so a sentence-transformers index returned meaningless
    scores. The ingestion manifest now records the backend and model.
    """
    manifest = _manifest_for(index_path)
    if embedder is None:
        if manifest is None:
            # Legacy indexes without a manifest can only have come from hashing.
            embedder = make_embedder("hashing", dimension=dimension)
        else:
            embedder = make_embedder(
                str(manifest.get("embedding_backend", "hashing")),
                dimension=int(manifest.get("embedding_dimension", dimension)),
                model_name=str(
                    manifest.get("embedding_model") or "sentence-transformers/all-MiniLM-L6-v2"
                ),
            )
    if embedder.dimension != dimension:
        raise ValueError(
            f"Query embedder dimension {embedder.dimension} does not match index dimension {dimension}"
        )
    return embedder


def search_local_index(
    index_path: str | Path,
    query: str,
    *,
    top_k: int = 5,
    embedder: Embedder | None = None,
) -> list[dict[str, Any]]:
    if not query.strip():
        raise ValueError("query must not be empty")
    if top_k <= 0:
        raise ValueError("top_k must be positive")
    index = Path(index_path)
    rows = list(read_jsonl(index))
    if not rows:
        return []
    dimension = len(rows[0].get("vector", []))
    if dimension <= 0:
        raise ValueError("The index does not contain vectors")
    query_vector = _query_embedder(index, dimension, embedder).encode([query])[0]
    ranked = sorted(
        (
            {
                "id": row["id"],
                "document_id": row["document_id"],
                "title": row["title"],
                "text": row["text"],
                "source": row["source"],
                "tags": row.get("tags", []),
                "score": round(cosine_similarity(query_vector, row["vector"]), 6),
            }
            for row in rows
        ),
        key=lambda item: (-item["score"], item["id"]),
    )
    return ranked[:top_k]


def main() -> None:
    parser = argparse.ArgumentParser(description="Search a local SNAP evidence index")
    parser.add_argument("--index", default="outputs/radar/evidence_index.jsonl")
    parser.add_argument("--query", required=True)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--output")
    args = parser.parse_args()
    results = search_local_index(args.index, args.query, top_k=args.top_k)
    if args.output:
        write_json(results, args.output)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
