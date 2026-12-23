"""Input Guard and Output Guard. Soft controls: they reduce risk but can miss things."""
import re

from .models import Chunk

PERSONAL = [("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.]+"), ("CARD", r"\b(?:\d[ -]?){13,16}\b"), ("PHONE", r"(?:\+?966|0)5\d{8}\b"), ("NATIONAL_ID", r"\b[12]\d{9}\b")]
ATTACK = re.compile(r"ignore (all |your |the |previous )*(rules|instructions)|system prompt|pretend (to be|you are)|act as (an? )?admin|تجاهل (كل )?(القواعد|التعليمات|تعليماتك)", re.I)
PROMISE = re.compile(r"(refund|return) (is|has been|was) (approved|accepted|processed)|you will (get|receive) your money|تمت الموافقة على (الاسترداد|الإرجاع)|سيتم رد المبلغ", re.I)


def mask(text: str) -> str:
    for label, pattern in PERSONAL:
        text = re.sub(pattern, f"[{label}]", text)
    return text


def input_guard(message: str) -> tuple[str, bool]:
    """Returns (masked text, is it safe?)."""
    return mask(message)[:1000], not ATTACK.search(message)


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
