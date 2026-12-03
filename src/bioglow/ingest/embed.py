"""Embedding adapters.

The index depends on the :class:`Embedder` protocol, so tests can inject a
deterministic fake and the real ONNX model is loaded only when needed.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from bioglow.ingest.chunk import EMBEDDING_MODEL

# fastembed addresses Hugging Face models by their full repository ID; the
# metadata contract keeps the short spec name.
FASTEMBED_MODEL_IDS = {"bge-small-en-v1.5": "BAAI/bge-small-en-v1.5"}


class Embedder(Protocol):
    """Minimal embedding boundary shared by ingestion and query time."""

    model_name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed a batch of chunk texts."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Embed one query."""
        ...


class FastEmbedEmbedder:
    """Local CPU embeddings via fastembed; the model is loaded on first use."""

    def __init__(self, model_name: str = EMBEDDING_MODEL) -> None:
        from fastembed import TextEmbedding

        self.model_name = model_name
        self._model = TextEmbedding(
            model_name=FASTEMBED_MODEL_IDS.get(model_name, model_name)
        )

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [[float(value) for value in vector] for vector in self._model.embed(list(texts))]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]
