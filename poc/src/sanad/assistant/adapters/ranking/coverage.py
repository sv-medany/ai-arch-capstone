"""Re-ranking without a model."""
from ....shared.text import meanings
from ...domain.models import Chunk
from ...domain.ranking import idf


class CoverageReranker:
    """How much of the question does this clause cover? Rare words count more."""
    minimum = 0.45

    def score(self, question: str, chunks: list[Chunk], corpus: list[Chunk]) -> list[float]:
        vocabulary = [set(meanings(c.text)) for c in corpus]
        weights = {}
        for word in set(meanings(question)):
            found_in = sum(word in v for v in vocabulary)
            weights[word] = idf(found_in, len(vocabulary)) if found_in else 0.3     # unknown words tell us little
        total = sum(weights.values()) or 1.0
        return [sum(w for word, w in weights.items() if word in set(meanings(c.text))) / total for c in chunks]
