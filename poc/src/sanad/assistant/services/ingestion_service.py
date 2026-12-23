"""Offline path: policies in, tested index out. Customers keep using the old index until the switch."""
import hashlib
import json
import time

from ...shared.llm.ports import Embedder
from ..domain.chunking import RejectedPolicy, close_older_versions, parse_policy
from ..domain.models import Chunk, IndexCheck, IngestionRun, RunStatus
from ..domain.ports import PolicyStore, VectorIndex
from ..domain.repositories import IngestionRunRepository
from .retrieval_service import RetrievalService


class IngestionService:
    def __init__(self, store: PolicyStore, embedder: Embedder, index: VectorIndex, retrieval: RetrievalService, runs: IngestionRunRepository,
                 checks: list[IndexCheck], batch_size: int = 4):
        self.store, self.embedder, self.index, self.retrieval, self.runs = store, embedder, index, retrieval, runs
        self.checks, self.batch_size = checks, batch_size

    def run_if_changed(self, today: str) -> IngestionRun | None:
        """Returns None when the documents are the same as last time."""
        documents = self.store.documents()
        fingerprint = hashlib.sha256(json.dumps([self.embedder.name, documents], sort_keys=True).encode()).hexdigest()
        last = self.runs.latest()
        if last and last[0].fingerprint == fingerprint:
            return None
        started, clauses, embedded = time.perf_counter(), 0, 0
        try:
            chunks = close_older_versions([chunk for raw in documents.values() for chunk in parse_policy(raw)])
            clauses = len(chunks)
            embedded = self._publish(chunks, today)
            status, note = RunStatus.LIVE, "new index is live"
        except RejectedPolicy as reason:
            status, note = RunStatus.REJECTED, f"{reason}. The old index stays live"
        run = IngestionRun(fingerprint, status, clauses, embedded, round(time.perf_counter() - started, 2), note)
        self.runs.add(run)
        return run

    def _publish(self, chunks: list[Chunk], today: str) -> int:
        if not chunks:
            raise RejectedPolicy("there are no documents")
        vectors = self.index.known_vectors(self.embedder.name)
        new = list(dict.fromkeys(c.text for c in chunks if c.text not in vectors))
        for start in range(0, len(new), self.batch_size):                 # small batches, so chat never waits long
            batch = new[start:start + self.batch_size]
            vectors.update(zip(batch, self.embedder.embed_documents(batch), strict=True))
        name = self.index.build(chunks, [vectors[c.text] for c in chunks], self.embedder.name)
        try:
            self._quality_gate(name, today)
        except RejectedPolicy:
            self.index.discard(name)
            raise
        self.index.go_live(name)
        return len(new)

    def _quality_gate(self, name: str, today: str) -> None:
        for check in self.checks:
            found = self.retrieval.run(check.question, check.language, today, name)
            if not any(check.must_find in chunk.text for chunk in found):
                raise RejectedPolicy(f"test question failed: '{check.question}'")
