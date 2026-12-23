"""Stand-ins with no model and no download, for tests, CI and reviewers without a GPU."""
import math
import zlib

from ...domain.models import Chunk
from ...domain.ranking import idf
from ...domain.text import meanings


class HashEmbedder:
    name = "offline-hash-v1"

    def __init__(self, size: int = 512):
        self.size = size

    def embed_question(self, text: str) -> list[float]:
        vector = [0.0] * self.size
        for word in meanings(text):
            vector[zlib.crc32(word.encode()) % self.size] += 1.0
            for i in range(len(word) - 2):
                vector[zlib.crc32(word[i:i + 3].encode()) % self.size] += 0.2
        length = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / length for x in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_question(t) for t in texts]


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
