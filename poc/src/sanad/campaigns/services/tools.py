"""The agent's tools. There is no send tool and no approve tool, on purpose."""
import json
import logging
from abc import ABC, abstractmethod
from copy import deepcopy
from dataclasses import replace

from pydantic import ValidationError

from ...shared.llm.models import ToolCall, ToolSpec
from ...shared.time_limit import TimeLimit, TookTooLong
from ..domain.message_check import message_problems
from ..domain.models import Draft
from ..domain.repositories import AudienceRepository, CatalogueRepository
from ..domain.rules import choose_products, is_high_risk, problems
from .tool_models import CountAudienceInput, FindProductsInput, SaveDraftInput, ToolContext, ToolError, ToolInput, ToolResult, UpdateBriefInput


class Tool(ABC):
    name: str
    description: str
    accepts: type[ToolInput]
    only_reads = False                 # reading twice is harmless, so a failed read gets a second try

    @abstractmethod
    def run(self, context: ToolContext, given: ToolInput) -> ToolResult: ...


class UpdateBrief(Tool):
    name = "update_brief"
    description = "Record what the manager decided. Send only the fields that changed."
    accepts = UpdateBriefInput

    def __init__(self, catalogue: CatalogueRepository, audience: AudienceRepository):
        self.catalogue, self.audience = catalogue, audience

    def run(self, context: ToolContext, given: UpdateBriefInput) -> ToolResult:
        if given.segment is not None and given.segment not in self.audience.segments():
            return unknown_segment(self.audience)
        wanted = {*(given.must_include or []), *(given.must_leave_out or [])}
        if unknown := wanted - {p.sku for p in self.catalogue.get(context.category, list(wanted))}:
            return ToolResult(f"Not in your category: {', '.join(sorted(unknown))}", ToolError.NOT_FOUND)
        changes = given.model_dump(exclude_none=True)
        for name, value in changes.items():
            setattr(context.brief, name, value)
        return ToolResult(f"Saved: {json.dumps(changes, ensure_ascii=False)}")


class FindProducts(Tool):
    name = "find_products"
    description = "Search the manager's own category."
    accepts = FindProductsInput
    only_reads = True

    def __init__(self, catalogue: CatalogueRepository):
        self.catalogue = catalogue

    def run(self, context: ToolContext, given: FindProductsInput) -> ToolResult:
        found = self.catalogue.search(context.category, given.words)
        return ToolResult("\n".join(f"{p.sku}: {p.name}, {p.stock} in stock, SAR {p.price:.0f}" for p in found) or "Nothing found")


class CountAudience(Tool):
    name = "count_audience"
    description = "How many customers in a segment have agreed to marketing messages."
    accepts = CountAudienceInput
    only_reads = True

    def __init__(self, audience: AudienceRepository):
        self.audience = audience

    def run(self, context: ToolContext, given: CountAudienceInput) -> ToolResult:
        if given.segment not in self.audience.segments():
            return unknown_segment(self.audience)
        return ToolResult(f"{self.audience.count(given.segment)} customers")


class SaveDraft(Tool):
    name = "save_draft"
    description = "Save a new draft version. The manager's included and left-out products are always applied."
    accepts = SaveDraftInput

    def __init__(self, catalogue: CatalogueRepository, audience: AudienceRepository):
        self.catalogue, self.audience = catalogue, audience

    def run(self, context: ToolContext, given: SaveDraftInput) -> ToolResult:
        brief = context.brief
        if not brief.segment:
            return ToolResult("Not saved. Ask the manager which segment to target", ToolError.INVALID_INPUT)
        skus = choose_products(self.catalogue.get(context.category, given.products), brief)
        products = self.catalogue.get(context.category, skus)
        if found := problems(products, brief, brief.discount):
            return ToolResult("Not saved. " + "; ".join(found), ToolError.NOT_ALLOWED)
        if found := message_problems(brief, products, given.message_ar, given.message_en):
            return ToolResult(f"Not saved: {'; '.join(found)}. Call save_draft again with corrected messages", ToolError.NOT_ALLOWED)
        version = context.draft.version + 1 if context.draft else 1
        draft = Draft(version, skus, brief.discount, brief.segment, self.audience.count(brief.segment), given.message_ar, given.message_en)
        if context.draft and draft == replace(context.draft, version=version, status=draft.status, approvals=[]):
            return ToolResult(f"Nothing changed, so version {context.draft.version} stays.")
        context.draft = draft
        return ToolResult(f"Saved version {version} with {', '.join(skus)}." + (" It will also need the marketing lead." if is_high_risk(context.draft) else ""))


def unknown_segment(audience: AudienceRepository) -> ToolResult:
    return ToolResult(f"Unknown segment. Choose one of: {', '.join(audience.segments())}", ToolError.NOT_FOUND)


class Toolbox:
    """The only way the agent reaches a tool: finds it, checks the input, runs it within the time limit."""

    def __init__(self, tools: list[Tool], limit: TimeLimit | None = None):
        self.tools, self.limit = {t.name: t for t in tools}, limit or TimeLimit()

    def specs(self) -> list[ToolSpec]:
        return [ToolSpec(t.name, t.description, t.accepts.model_json_schema()) for t in self.tools.values()]

    def run(self, call: ToolCall, context: ToolContext) -> ToolResult:
        tool = self.tools.get(call.name)
        if tool is None:
            return ToolResult(f"There is no tool called {call.name}", ToolError.NOT_FOUND)
        try:
            given = tool.accepts.model_validate(call.arguments)
        except ValidationError as error:
            return ToolResult("Wrong input: " + "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()), ToolError.INVALID_INPUT)
        # The tool works on a copy. One that we gave up on may still finish, and must not change the campaign then.
        copy = deepcopy(context)
        try:
            result = self.limit.run(lambda: tool.run(copy, given), tries=2 if tool.only_reads else 1)
        except TookTooLong:
            return ToolResult(f"{tool.name} did not answer in time. Nothing was saved", ToolError.TIMEOUT)
        except Exception:                                      # a broken tool must not end the conversation
            logging.getLogger(__name__).exception("%s failed", tool.name)
            return ToolResult(f"{tool.name} is not working right now. Nothing was saved", ToolError.UNAVAILABLE)
        if result.error is None:
            context.brief, context.draft = copy.brief, copy.draft
        return result


def build_toolbox(catalogue: CatalogueRepository, audience: AudienceRepository) -> Toolbox:
    return Toolbox([UpdateBrief(catalogue, audience), FindProducts(catalogue), CountAudience(audience), SaveDraft(catalogue, audience)])
