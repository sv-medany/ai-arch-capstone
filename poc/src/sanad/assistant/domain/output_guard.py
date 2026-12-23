"""Output Guard: checks a draft before the customer sees it."""
import re

from ...shared.security.guards import mask
from .models import Chunk

PROMISE = re.compile(r"(refund|return) (is|has been|was) (approved|accepted|processed)|you will (get|receive) your money|تمت الموافقة على (الاسترداد|الإرجاع)|سيتم رد المبلغ", re.I)


def output_guard(answer: str, chunks: list[Chunk]) -> list[str]:
    """Returns a list of problems. An empty list means the answer may be shown."""
    problems = []
    cited = set(re.findall(r"\[([\w-]+-v\d+#\d+)\]", answer))
    if chunks and not cited:
        problems.append("no source cited")
    if cited - {c.id for c in chunks}:
        problems.append("cites a source we did not retrieve")
    if PROMISE.search(answer):
        problems.append("promises a refund")
    if mask(answer) != answer:
        problems.append("contains personal data")
    return problems
