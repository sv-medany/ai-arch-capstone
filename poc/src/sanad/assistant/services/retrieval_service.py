"""Find the right clauses: filter by date, search twice, merge, re-rank."""
import logging
from dataclasses import replace

from ...shared.llm.ports import Embedder, ModelUnavailable
from ..domain.models import Chunk
from ..domain.ports import Reranker, VectorIndex
from ..domain.ranking import bm25, rrf


class RetrievalService:
    def __init__(self, embedder: Embedder, index: VectorIndex, reranker: Reranker, minimum: float, wide: int = 20, keep: int = 5):
        self.embedder, self.index, self.reranker, self.minimum, self.wide, self.keep = embedder, index, reranker, minimum, wide, keep
        self.words_are_enough = True                    # customers get an answer without the embedding model. Tests must not

    def run(self, question: str, language: str, date: str, name: str | None = None) -> list[Chunk]:
        """Searches the live index, or the named one while it is being tested."""
        shortlist, allowed = self.shortlist(question, language, date, name)
        if not shortlist:
            return []
        scores = self.reranker.score(question, shortlist, allowed)
        ranked = sorted((replace(c, score=round(s, 2)) for c, s in zip(shortlist, scores, strict=True)), key=lambda c: c.score, reverse=True)
        return [c for c in ranked if c.score >= self.minimum][: self.keep]

    def shortlist(self, question: str, language: str, date: str, name: str | None = None) -> tuple[list[Chunk], list[Chunk]]:
        """Both searches merged with RRF, before re-ranking. Also returns every clause in force."""
        allowed = self.index.in_force(language, date, name)
        if not allowed:
            return [], []
        by_id = {c.id: c for c in allowed}
        by_words = bm25(question, allowed)[: self.wide]
        try:
            vector = self.embedder.embed_question(question)
        except ModelUnavailable as problem:
            if name or not self.words_are_enough:                       # a test needs the real search
                raise
            logging.getLogger(__name__).warning("searching by words only: %s", problem)
            return [by_id[found] for found in dict.fromkeys([*by_words, *by_id])][: self.wide], allowed       # the re-ranker picks from the rest too
        by_meaning = self.index.nearest(vector, language, date, self.embedder.name, self.wide, name, self.embedder.minimum_similarity)
        order = rrf([[c.id for c in by_meaning], by_words])[: self.wide]
        return [by_id[found] for found in order if found in by_id], allowed      # a new index may go live between the two searches
