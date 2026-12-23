"""Offline path: policies in, searchable index out. Nobody is waiting."""
from ...shared.llm.ports import Embedder
from ..domain.chunking import parse_policy
from ..domain.ports import VectorIndex


class IngestionService:
    def __init__(self, embedder: Embedder, index: VectorIndex, batch_size: int = 4):
        self.embedder, self.index, self.batch_size = embedder, index, batch_size

    def run(self, documents: list[str]) -> int:
        chunks = [chunk for raw in documents for chunk in parse_policy(raw)]
        vectors: list[list[float]] = []
        for i in range(0, len(chunks), self.batch_size):      # small batches, so chat never waits long
            vectors += self.embedder.embed_documents([c.text for c in chunks[i:i + self.batch_size]])
        self.index.replace_all(chunks, vectors, self.embedder.name)
        return len(chunks)
