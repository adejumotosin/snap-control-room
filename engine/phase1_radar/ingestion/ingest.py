from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Iterable

from phase1_radar.ingestion.embeddings import make_embedder
from phase1_radar.ingestion.preprocess import preprocess_records
from phase1_radar.ingestion.stores import (
    LocalVectorStore,
    MilvusVectorStore,
    Neo4jEvidenceGraph,
)
from tools.utils import read_jsonl, write_json


def load_records(paths: Iterable[str | Path]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for raw_path in paths:
        path = Path(raw_path)
        if not path.exists():
            raise FileNotFoundError(path)
        suffix = path.suffix.lower()
        if suffix == ".jsonl":
            output.extend(read_jsonl(path))
        elif suffix == ".json":
            value = json.loads(path.read_text(encoding="utf-8"))
            output.extend(value if isinstance(value, list) else [value])
        elif suffix == ".csv":
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                output.extend(dict(row) for row in csv.DictReader(handle))
        elif suffix in {".txt", ".md"}:
            output.append(
                {
                    "title": path.stem.replace("_", " ").title(),
                    "text": path.read_text(encoding="utf-8"),
                    "source": str(path),
                }
            )
        else:
            raise ValueError(f"Unsupported input format: {path}")
    return output


def ingest_documents(
    input_paths: Iterable[str | Path],
    output_dir: str | Path,
    *,
    embedding_backend: str = "hashing",
    dimension: int = 128,
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    storage_backend: str = "local",
    collection_name: str = "snap_documents",
    write_graph: bool = False,
    mask_pii: bool = True,
) -> dict[str, Any]:
    records = load_records(input_paths)
    chunks = preprocess_records(records, mask_pii=mask_pii)
    embedder = make_embedder(embedding_backend, dimension=dimension, model_name=model_name)

    vectors = embedder.encode([chunk.text for chunk in chunks])
    indexed = []
    graph_rows = []
    for chunk, vector in zip(chunks, vectors):
        row = chunk.to_dict()
        graph_rows.append(row)
        indexed.append({**row, "vector": vector})

    target_dir = Path(output_dir)
    if storage_backend == "milvus":
        store = MilvusVectorStore(collection_name, embedder.dimension)
    elif storage_backend == "local":
        store = LocalVectorStore(target_dir / "evidence_index.jsonl")
    else:
        raise ValueError(f"Unknown storage backend: {storage_backend}")
    stored = store.upsert(indexed)

    graph_count = 0
    if write_graph:
        graph = Neo4jEvidenceGraph()
        try:
            graph_count = graph.upsert_chunks(graph_rows)
        finally:
            graph.close()

    manifest = {
        "documents_received": len(records),
        "documents_unique": len({chunk.document_id for chunk in chunks}),
        "chunks_stored": stored,
        "graph_chunks_stored": graph_count,
        "embedding_backend": embedding_backend,
        "embedding_dimension": embedder.dimension,
        "embedding_model": model_name if embedding_backend == "sentence-transformers" else None,
        "storage_backend": storage_backend,
    }
    write_json(manifest, target_dir / "ingestion_manifest.json")
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ingest evidence into the SNAP radar")
    parser.add_argument("inputs", nargs="+", help="JSONL, JSON, CSV, TXT, or Markdown files")
    parser.add_argument("--output", default="outputs/radar")
    parser.add_argument("--embedding-backend", choices=["hashing", "sentence-transformers"], default="hashing")
    parser.add_argument("--dimension", type=int, default=128)
    parser.add_argument("--storage-backend", choices=["local", "milvus"], default="local")
    parser.add_argument("--write-graph", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    manifest = ingest_documents(
        args.inputs,
        args.output,
        embedding_backend=args.embedding_backend,
        dimension=args.dimension,
        storage_backend=args.storage_backend,
        write_graph=args.write_graph,
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

