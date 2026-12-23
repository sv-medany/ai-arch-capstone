"""Online path: one chat turn, from message to checked answer."""
import time

from ...shared.llm.gateway import LLMGateway
from ...shared.llm.ports import ModelUnavailable
from ...shared.security.guards import input_guard
from ...shared.text import is_arabic
from ..domain.models import ChatContext, Chunk, Memory, Order, Reply, Trace, Turn
from ..domain.output_guard import output_guard
from ..domain.ports import OrderReader
from ..domain.routing import find_order_number, find_product, rewrite, route
from .memory import ConversationMemory
from .messages import ARABIC, FIXED, SYSTEM
from .retrieval import Retrieve


class Assistant:
    def __init__(self, retrieve: Retrieve, orders: OrderReader, memory: ConversationMemory, gateway: LLMGateway):
        self.retrieve, self.orders, self.memory, self.gateway = retrieve, orders, memory, gateway

    def chat(self, message: str, context: ChatContext) -> Reply:
        started = time.perf_counter()
        arabic = is_arabic(message)
        checked = input_guard(message)
        memory = self.memory.recall(context.conversation, context.customer_id)
        trace = Trace(question=checked.text)
        answer = self._answer(checked.text, arabic, memory, context, trace) if checked.safe else FIXED["blocked"][arabic]
        self.memory.remember(context.conversation, context.customer_id, Turn(checked.text, answer), memory.pinned)
        trace.ms = round((time.perf_counter() - started) * 1000)
        return Reply(answer, trace)

    def _answer(self, text: str, arabic: bool, memory: Memory, context: ChatContext, trace: Trace) -> str:
        pinned = memory.pinned
        pinned.product = find_product(text) or pinned.product          # a new value replaces the old one
        pinned.order_id = find_order_number(text) or pinned.order_id
        roads = route(text, pinned)
        trace.roads = sorted(roads)
        if "small_talk" in roads:
            return FIXED["hello"][arabic]

        order = None
        if "order" in roads:
            if pinned.order_id is None:
                return FIXED["which"][arabic]
            order = self.orders.get_order(pinned.order_id, context.customer_id)
            if order is None:
                pinned.order_id = None
                return FIXED["no_order"][arabic]
            pinned.product = ARABIC[order.item] if arabic else order.item

        chunks: list[Chunk] = []
        if "policy" in roads:
            trace.policy_date = order.bought if order else context.today      # the policy in force when they bought it
            trace.query = rewrite(text, pinned)
            chunks = self.retrieve.run(trace.query, "ar" if arabic else "en", trace.policy_date)
            trace.sources, trace.scores = [c.id for c in chunks], [c.score for c in chunks]
            if not chunks:
                return FIXED["unknown"][arabic]
        return self._write(text, arabic, memory, order, chunks, context, trace)

    def _write(self, text: str, arabic: bool, memory: Memory, order: Order | None, chunks: list[Chunk], context: ChatContext, trace: Trace) -> str:
        facts = self._order_facts(order, arabic) if order else ""
        prompt = build_prompt(text, facts, chunks, memory, context.today)
        for _ in range(2):                                     # one retry, then a human
            try:
                draft = self.gateway.complete(SYSTEM, prompt)
            except ModelUnavailable:
                trace.model = "none: showing the policy text"
                return excerpt(facts, chunks)
            trace.model, trace.problems = draft.host, output_guard(draft.text, chunks)
            if not trace.problems:
                return draft.text
        return FIXED["human"][arabic]

    @staticmethod
    def _order_facts(order: Order, arabic: bool) -> str:
        if arabic:
            return f"الطلب {order.id}: {ARABIC[order.item]}، الحالة: {ARABIC[order.status]}، تاريخ الشراء: {order.bought}."
        return f"Order {order.id} ({order.item}) is {order.status}. You bought it on {order.bought}."


def build_prompt(text: str, facts: str, chunks: list[Chunk], memory: Memory, today: str) -> str:
    sources = "\n".join(f"[{c.id}] {c.text}" for c in chunks)
    recent = "\n".join(f"Customer: {t.question}\nSanad: {t.answer}" for t in memory.recent)
    parts = {"SOURCES": sources, "ORDER": facts, "TODAY": today, "EARLIER": memory.summary, "RECENT TURNS": recent, "QUESTION": text}
    return "\n\n".join(f"{name}:\n{value}" for name, value in parts.items() if value)


def excerpt(facts: str, chunks: list[Chunk]) -> str:
    """No model available: show the facts and the best matching clauses as they are written."""
    close = [c for c in chunks if c.score >= 0.85 * chunks[0].score][:2]
    return " ".join([facts] * bool(facts) + [f"{c.body} [{c.id}]" for c in close])
