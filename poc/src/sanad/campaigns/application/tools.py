"""The agent's tools. There is no send tool and no approve tool, on purpose.

Each tool returns text for the model. Add a tool by writing a class and listing it in TOOLS.
"""
import json
from typing import Protocol

from ..domain.models import Draft, Session
from ..domain.ports import AudienceCounter, Catalogue
from ..domain.rules import choose_products, is_high_risk, problems

TEXT, SKUS = {"type": "string"}, {"type": "array", "items": {"type": "string"}}


class Tool(Protocol):
    name: str
    description: str
    parameters: dict

    def run(self, session: Session, arguments: dict) -> str: ...


class UpdateBrief:
    name = "update_brief"
    description = "Record what the manager decided. Send only the fields that changed. Lists replace the old list."
    parameters = {"goal": TEXT, "segment": TEXT, "discount": {"type": "integer", "minimum": 0, "maximum": 70}, "must_include": SKUS, "must_leave_out": SKUS}

    def __init__(self, catalogue: Catalogue, audience: AudienceCounter):
        self.catalogue, self.audience = catalogue, audience

    def run(self, session: Session, arguments: dict) -> str:
        changes = {k: v for k, v in arguments.items() if k in self.parameters and v is not None}
        if "segment" in changes and changes["segment"] not in self.audience.segments():
            return f"Unknown segment. Choose one of: {', '.join(self.audience.segments())}"
        if "discount" in changes and not 0 <= int(changes["discount"]) <= 70:
            return "The discount must be between 0 and 70"
        for key in ("must_include", "must_leave_out"):
            unknown = set(changes.get(key, [])) - {p.sku for p in self.catalogue.get(session.category, changes.get(key, []))}
            if unknown:
                return f"Not in your category: {', '.join(sorted(unknown))}"
        for key, value in changes.items():
            setattr(session.brief, key, int(value) if key == "discount" else value)
        return f"Saved: {json.dumps(changes, ensure_ascii=False)}"


class FindProducts:
    name = "find_products"
    description = "Search the manager's own category. Leave words empty to list everything."
    parameters = {"words": TEXT}

    def __init__(self, catalogue: Catalogue):
        self.catalogue = catalogue

    def run(self, session: Session, arguments: dict) -> str:
        found = self.catalogue.search(session.category, str(arguments.get("words", "")))
        return "\n".join(f"{p.sku}: {p.name}, {p.stock} in stock, SAR {p.price:.0f}" for p in found) or "Nothing found"


class CountAudience:
    name = "count_audience"
    description = "How many customers in a segment have agreed to marketing messages."
    parameters = {"segment": TEXT}

    def __init__(self, audience: AudienceCounter):
        self.audience = audience

    def run(self, session: Session, arguments: dict) -> str:
        segment = arguments.get("segment")
        if segment not in self.audience.segments():
            return f"Unknown segment. Choose one of: {', '.join(self.audience.segments())}"
        return f"{self.audience.count(segment)} customers"


class SaveDraft:
    name = "save_draft"
    description = "Save a new draft version. The manager's included and left-out products are always applied."
    parameters = {"products": SKUS, "message_ar": TEXT, "message_en": TEXT}

    def __init__(self, catalogue: Catalogue, audience: AudienceCounter):
        self.catalogue, self.audience = catalogue, audience

    def run(self, session: Session, arguments: dict) -> str:
        brief = session.brief
        if not brief.segment:
            return "Not saved. Ask the manager which segment to target"
        messages = {k: str(arguments.get(k, "")).strip() for k in ("message_ar", "message_en")}
        if not all(messages.values()):
            return "Not saved. Both an Arabic and an English message are needed"
        skus = choose_products(self.catalogue.get(session.category, arguments.get("products") or []), brief)
        products = self.catalogue.get(session.category, skus)
        if found := problems(products, brief, brief.discount):
            return "Not saved. " + "; ".join(found)
        version = session.draft.version + 1 if session.draft else 1
        session.draft = Draft(version, skus, brief.discount, brief.segment, self.audience.count(brief.segment), **messages)
        return f"Saved version {version} with {', '.join(skus)}." + (" It will also need the marketing lead." if is_high_risk(session.draft) else "")


def build_tools(catalogue: Catalogue, audience: AudienceCounter) -> dict[str, Tool]:
    tools = (UpdateBrief(catalogue, audience), FindProducts(catalogue), CountAudience(audience), SaveDraft(catalogue, audience))
    return {t.name: t for t in tools}


def describe(tools: dict[str, Tool]) -> list[dict]:
    """The format models expect."""
    return [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": {"type": "object", "properties": t.parameters}}} for t in tools.values()]
