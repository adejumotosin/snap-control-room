from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from phase1_radar.ingestion.embeddings import HashingEmbedder, cosine_similarity
from tools.utils import read_jsonl, write_json


def search_local_index(index_path: str | Path, query: str, *, top_k: int = 5) -> list[dict[str, Any]]:
    if not query.strip():
        raise ValueError("query must not be empty")
    if top_k <= 0:
        raise ValueError("top_k must be positive")
    rows = list(read_jsonl(index_path))
    if not rows:
        return []
    dimension = len(rows[0].get("vector", []))
    if dimension <= 0:
        raise ValueError("The index does not contain vectors")
    query_vector = HashingEmbedder(dimension=dimension).encode([query])[0]
    ranked = sorted(
        (
            {
                "id": row["id"],
                "document_id": row["document_id"],
                "title": row["title"],
                "text": row["text"],
                "source": row["source"],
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

