"""Which model may be the judge? Run: python -m sanad.quality.compare_judges gemma3:12b command-r7b-arabic:7b"""
import sys
import time
from dataclasses import replace

from ..shared.config import Settings
from ..shared.llm.ports import ModelUnavailable
from .adapters.judge_cases import labelled_answers
from .bootstrap import EVALS, build_judge
from .domain.judging import MINIMUM_KAPPA, QUESTIONS, Agreement, Labelled, Verdict, agreement
from .services.judge_service import Judge


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    settings, labelled = Settings(), labelled_answers(EVALS / "judge_cases.json")
    passed = [compare(judge, labelled) for name in sys.argv[1:] or [settings.judge_model] if (judge := build_judge(replace(settings, judge_model=name)))]
    return not any(passed)


def compare(judge: Judge, labelled: list[Labelled]) -> bool:
    started = time.perf_counter()
    try:
        verdicts = [judge.judge(item.case) for item in labelled]
    except ModelUnavailable as problem:
        print(f"{judge.name}: no verdicts, {problem}")
        return False
    agreements = agreement(labelled, verdicts)
    show_disagreements(labelled, verdicts)
    show(judge.name, agreements, (time.perf_counter() - started) / len(labelled))
    return all(found.good_enough for found in agreements)


def show(name: str, agreements: list[Agreement], seconds: float) -> None:
    scores = ", ".join(f"{found.language} {found.question} {found.kappa:.2f}" for found in agreements)
    verdict = "may judge" if all(found.good_enough for found in agreements) else f"may not judge, every score must reach {MINIMUM_KAPPA}"
    print(f"{name}: {scores} | {seconds:.1f} s per answer | {verdict}", flush=True)


def show_disagreements(labelled: list[Labelled], verdicts: list[Verdict]) -> None:
    """Worth reading: sometimes the label is wrong, not the judge."""
    for item, verdict in zip(labelled, verdicts, strict=True):
        for question in QUESTIONS:
            if (said := getattr(verdict, question)) != getattr(item.label, question):
                print(f"  {item.case.language} | {item.case.name} | {question}: the judge says {said}, the person says {not said}. {verdict.reason}")


if __name__ == "__main__":
    sys.exit(main())
