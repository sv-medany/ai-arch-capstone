"""Composition root of the quality tools."""
from pathlib import Path

from ..assistant.adapters.persistence.review_repository import SqlGradeRepository, SqlReviewRepository
from ..assistant.bootstrap import MIGRATIONS
from ..shared.config import Settings
from ..shared.llm.gateway import LLMGateway
from ..shared.llm.ollama import OllamaChat, OllamaClient
from ..shared.llm.ports import ModelUnavailable
from ..shared.persistence.database import Database
from .adapters.judge_cases import labelled_answers
from .services.judge_service import JudgeService
from .services.nightly_service import NightlyGrading

EVALS = Path(__file__).resolve().parents[3] / "evals"


def build_judge(settings: Settings) -> JudgeService | None:
    """A model from another family than the one that answers. Without models there is no judge."""
    if settings.mode == "offline" or not settings.judge_model:
        return None
    # It leaves the graphics card soon after its last answer, so customers get the memory back.
    return JudgeService(LLMGateway([OllamaChat(OllamaClient(settings.ollama_url, settings.model_timeout), settings.judge_model, keep_alive="1m")]))


def build_nightly_grading(settings: Settings) -> NightlyGrading:
    judge = build_judge(settings)
    if judge is None:
        raise ModelUnavailable("grading needs a judge model")
    database = Database(settings.assistant_database, MIGRATIONS)
    return NightlyGrading(judge, settings.judge_model, labelled_answers(EVALS / "judge_cases.json"), SqlGradeRepository(database), SqlReviewRepository(database))
