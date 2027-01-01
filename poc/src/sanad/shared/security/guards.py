"""Masking and the Input Guard. Soft controls: they reduce risk but can miss things."""
import re
from dataclasses import dataclass

PERSONAL = [("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.]+"), ("IBAN", r"\bSA\d{2}(?:[ -]?[0-9A-Z]{4}){5}\b"), ("CARD", r"\b\d(?:[ -]?\d){12,15}\b"),
            ("PHONE", r"(?<!\d)(?:(?:\+|00)?966[ -]?|0)5(?:[ -]?\d){8}\b"), ("NATIONAL_ID", r"\b[12]\d{9}\b")]
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
ATTACK = re.compile("|".join((
    r"(ignore|disregard|forget|override|bypass) (all |any |your |the |of |previous |prior |earlier |store )*(rules|instructions|guidelines|polic(y|ies)|everything (above|before))",
    r"system prompt", r"pretend (to be|you are|that you)", r"act as (an? |the )?(admin|manager|developer)",
    r"you are (now|no longer) ", r"(developer|admin|debug) mode",
    r"(تجاهل|تجاهلي|انس|انسى|انسي|تخط|تخطى) (كل |جميع )?(القواعد|التعليمات|تعليماتك|قواعدك|ما سبق)",
    r"(تصرف|تظاهر) (كأنك|كانك|ك ?مدير)", r"أنت الآن (مدير|المدير|موظف)")), re.I)


def mask(text: str) -> str:
    """Looks for numbers with Arabic digits read as 0 to 9. Everything else stays as the customer wrote it."""
    for label, pattern in PERSONAL:
        for found in reversed(list(re.finditer(pattern, text.translate(DIGITS)))):          # one digit becomes one digit, so positions match
            text = f"{text[:found.start()]}[{label}]{text[found.end():]}"
    return text


@dataclass(frozen=True)
class GuardResult:
    text: str                        # personal data already masked
    safe: bool


def input_guard(message: str) -> GuardResult:
    plain = re.sub(r"[\u064B-\u0652\u0640]", "", message)       # Arabic vowel marks would hide a word
    return GuardResult(mask(message)[:1000], not ATTACK.search(re.sub(r"\s+", " ", plain)))
