from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from phase1_radar.ingestion.embeddings import HashingEmbedder, cosine_similarity
from phase1_radar.ingestion.ingest import ingest_documents
from phase1_radar.ingestion.preprocess import clean_text, preprocess_records
from phase1_radar.ingestion.search import search_local_index


class IngestionTests(unittest.TestCase):
    def test_masks_pii_and_normalises_whitespace(self) -> None:
        cleaned = clean_text("Email me at test@example.com   or +234 801 234 5678")
        self.assertEqual(cleaned, "Email me at [EMAIL] or [PHONE]")

    def test_deduplicates_documents(self) -> None:
        record = {"title": "Same", "text": "A sufficiently long repeated document for testing."}
        chunks = preprocess_records([record, record], chunk_words=10, overlap_words=0)
        self.assertEqual(len(chunks), 1)

    def test_hashing_embedder_is_deterministic(self) -> None:
        embedder = HashingEmbedder(dimension=64)
        first, second = embedder.encode(["employment support", "employment support"])
        self.assertEqual(first, second)
        self.assertAlmostEqual(cosine_similarity(first, second), 1.0, places=6)

    def test_end_to_end_local_ingestion(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "evidence.jsonl"
            source.write_text(
                json.dumps({"id": "one", "title": "Note", "text": "Clear information builds trust."}) + "\n",
                encoding="utf-8",
            )
            output = Path(temp_dir) / "output"
            manifest = ingest_documents([source], output, dimension=32)
            self.assertEqual(manifest["chunks_stored"], 1)
            self.assertEqual(manifest["embedding_dimension"], 32)
            self.assertTrue((output / "evidence_index.jsonl").is_file())
            results = search_local_index(output / "evidence_index.jsonl", "clear trust", top_k=1)
            self.assertEqual(results[0]["document_id"], "one")


if __name__ == "__main__":
    unittest.main()
