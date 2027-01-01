import pytest

from sanad.quality.adapters.judge_cases import labelled_answers
from sanad.quality.bootstrap import EVALS
from sanad.quality.compare_judges import compare
from sanad.quality.domain.judging import Verdict
from sanad.quality.services.judge_service import Judge
from sanad.shared.llm.ports import ModelUnavailable

LABELLED = labelled_answers(EVALS / "judge_cases.json")


class Says(Judge):
    name = "fake"

    def __init__(self, verdict):
        self.verdict = verdict

    def judge(self, case):
        return self.verdict(case)


def label(case):
    return next(item.label for item in LABELLED if item.case == case)


@pytest.mark.parametrize("verdict,good", [(label, True), (lambda case: Verdict(True, True), False)])
def test_only_a_judge_that_agrees_with_people_passes(verdict, good, capsys):
    assert compare(Says(verdict), LABELLED) is good
    assert ("may not judge" in capsys.readouterr().out) is not good


def test_a_missing_model_is_reported_and_does_not_crash(capsys):
    def missing(case):
        raise ModelUnavailable("not installed")

    assert compare(Says(missing), LABELLED) is False and "no verdicts" in capsys.readouterr().out


def test_every_disagreement_is_listed(capsys):
    compare(Says(lambda case: Verdict(True, True, "looks fine")), LABELLED)
    wrong = sum(not item.label.supported for item in LABELLED) + sum(not item.label.correct for item in LABELLED)
    assert capsys.readouterr().out.count("looks fine") == wrong
