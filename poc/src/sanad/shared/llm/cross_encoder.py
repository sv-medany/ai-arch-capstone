"""A cross-encoder that runs inside this process. It reads the question and one text together, in Arabic or English."""
import math
from threading import Lock

from .ports import ModelUnavailable, RelevanceModel


class CrossEncoder(RelevanceModel):
    def __init__(self, model: str, encoder=None):
        self.name, self.encoder, self.lock = model, encoder, Lock()

    def score(self, question: str, texts: list[str]) -> list[float]:
        try:
            with self.lock:
                self.encoder = self.encoder or self._load()                     # downloads once, on first use
                return [1 / (1 + math.exp(-x)) for x in self.encoder.rerank(question, texts)]
        except Exception as error:                                              # a missing file, no memory or no network: all mean "not now"
            raise ModelUnavailable(f"{self.name}: {error}") from error

    def _load(self):
        from fastembed.rerank.cross_encoder import TextCrossEncoder             # only loaded when used, because it is large
        return TextCrossEncoder(self.name)
