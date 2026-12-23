"""Composition root of the quality tools."""
from pathlib import Path

from ..shared.config import Settings
from ..shared.llm.gateway import LLMGateway
from ..shared.llm.ollama import OllamaChat, OllamaClient
from .services.judge_service import Judge, JudgeService
from .services.word_judge import WordJudge

EVALS = Path(__file__).resolve().parents[3] / "evals"


def build_judge(settings: Settings) -> Judge | None:
    """A model from another family than the one that answers. Offline, word rules stand in for it."""
    if settings.mode == "offline":
        return WordJudge()
    if not settings.judge_model:
        return None
    # It leaves the graphics card soon after its last answer, so customers get the memory back.
    return JudgeService(LLMGateway([OllamaChat(OllamaClient(settings.ollama_url, settings.model_timeout), settings.judge_model, keep_alive="1m")]), settings.judge_model)
