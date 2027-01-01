from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass
from typing import Protocol, Sequence

TOKEN_RE = re.compile(r"[\w']+", re.UNICODE)


class Embedder(Protocol):
    dimension: int

    def encode(self, texts: Sequence[str]) -> list[list[float]]: ...


@dataclass(slots=True)
class HashingEmbedder:
    """Dependency-free, deterministic embedding baseline.

    This is suitable for tests and local demos. It uses signed feature hashing
    over unigrams and bigrams, then L2 normalises the vector.
    """

    dimension: int = 128

    def _features(self, text: str) -> list[str]:
        tokens = [token.lower() for token in TOKEN_RE.findall(text)]
        return tokens + [f"{a}::{b}" for a, b in zip(tokens, tokens[1:])]

    def _encode_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for feature in self._features(text):
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            integer = int.from_bytes(digest, "big")
            index = integer % self.dimension
            sign = 1.0 if integer & 1 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [round(value / norm, 8) for value in vector]

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._encode_one(text) for text in texts]


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "Install the ML extra first: python -m pip install -e '.[ml]'"
            ) from exc
        self._model = SentenceTransformer(model_name)
        self.dimension = int(self._model.get_sentence_embedding_dimension())

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        matrix = self._model.encode(list(texts), normalize_embeddings=True)
        return [[float(value) for value in row] for row in matrix]


def make_embedder(
    backend: str,
    *,
    dimension: int = 128,
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
) -> Embedder:
    """Build the embedder named in config or in an ingestion manifest."""
    if backend == "hashing":
        return HashingEmbedder(dimension=dimension)
    if backend == "sentence-transformers":
        return SentenceTransformerEmbedder(model_name)
    raise ValueError(f"Unknown embedding backend: {backend}")


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Vectors must have the same dimension")
    denominator = math.sqrt(sum(x * x for x in left)) * math.sqrt(sum(y * y for y in right))
    if not denominator:
        return 0.0
    return sum(x * y for x, y in zip(left, right)) / denominator

