"""Campaign rules, in code. The model can't talk its way past these."""
from .models import Brief, Draft, DraftStatus, Product

MINIMUM_MARGIN = 0.15
MINIMUM_STOCK = 20
BIG_DISCOUNT = 25
BIG_AUDIENCE = 10_000


class NotAllowed(Exception):
    """The step breaks a rule. The message is safe to show."""


def choose_products(found: list[Product], brief: Brief) -> list[str]:
    """The manager's choices always win over the model's."""
    chosen = {p.sku for p in found} | set(brief.must_include)
    return sorted(chosen - set(brief.must_leave_out))


def problems(products: list[Product], brief: Brief, discount: int) -> list[str]:
    found = [f"{p.sku} has only {p.stock} in stock" for p in products if p.stock < MINIMUM_STOCK]
    found += [f"{p.sku} keeps only {p.margin_after(discount):.0%} margin" for p in products if p.margin_after(discount) < MINIMUM_MARGIN]
    clash = set(brief.must_include) & set(brief.must_leave_out)
    return found + [f"{sku} is both included and left out" for sku in sorted(clash)] + (["no products"] if not products else [])


def is_high_risk(draft: Draft) -> bool:
    return draft.discount >= BIG_DISCOUNT or draft.audience >= BIG_AUDIENCE


def approve_as_manager(draft: Draft | None, version: int) -> DraftStatus:
    _same_version(draft, version, DraftStatus.DRAFT)
    return DraftStatus.WAITING_FOR_LEAD if is_high_risk(draft) else DraftStatus.APPROVED


def approve_as_lead(draft: Draft | None, version: int) -> DraftStatus:
    _same_version(draft, version, DraftStatus.WAITING_FOR_LEAD)
    return DraftStatus.APPROVED


def _same_version(draft: Draft | None, version: int, expected: DraftStatus) -> None:
    if draft is None or draft.version != version:
        raise NotAllowed("The draft has changed. Please review the latest version")
    if draft.status != expected:
        raise NotAllowed(f"This draft is already {draft.status}" if draft.status != DraftStatus.DRAFT else "The category manager has to approve first")
