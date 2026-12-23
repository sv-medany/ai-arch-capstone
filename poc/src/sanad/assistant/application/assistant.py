"""Online path: one chat turn, from message to checked answer."""
import time

from ...shared.llm.gateway import LLMGateway
from ...shared.llm.ports import ModelUnavailable
from ...shared.security.guards import input_guard
from ...shared.text import is_arabic
from ..domain.models import Chunk, Memory, Order, Reply
from ..domain.output_guard import output_guard
from ..domain.ports import OrderReader
from ..domain.routing import find_order_number, find_product, rewrite, route
from .memory import ConversationMemory
from .messages import ARABIC, FIXED, SYSTEM
from .retrieval import Retrieve


class Assistant:
    def __init__(self, retrieve: Retrieve, orders: OrderReader, memory: ConversationMemory, gateway: LLMGateway):
        self.retrieve, self.orders, self.memory, self.gateway = retrieve, orders, memory, gateway

    def chat(self, message: str, *, customer_id: str, conversation: str, today: str) -> Reply:
        """customer_id must come from a verified token, never from the message."""
        started = time.perf_counter()
        arabic = is_arabic(message)
        text, safe = input_guard(message)
        memory = self.memory.recall(conversation, customer_id)
        trace: dict = {"question": text, "roads": ["blocked"], "sources": []}
        answer = self._answer(text, arabic, memory, customer_id, today, trace) if safe else FIXED["blocked"][arabic]
        self.memory.remember(conversation, customer_id, text, answer, memory.pinned)
        trace["ms"] = round((time.perf_counter() - started) * 1000)
        return Reply(answer, trace)

    def _answer(self, text: str, arabic: bool, memory: Memory, customer_id: str, today: str, trace: dict) -> str:
        pinned = memory.pinned
        if product := find_product(text):
            pinned["product"] = product                        # replace, never pile up
        if number := find_order_number(text):
            pinned["order_id"] = number
        roads = route(text, pinned)
        trace["roads"] = sorted(roads)
        if "small_talk" in roads:
            return FIXED["hello"][arabic]

        order = None
        if "order" in roads:
            if "order_id" not in pinned:
                return FIXED["which"][arabic]
            order = self.orders.get_order(pinned["order_id"], customer_id)
            if order is None:
                del pinned["order_id"]
                return FIXED["no_order"][arabic]
            pinned["product"] = ARABIC[order.item] if arabic else order.item

        chunks: list[Chunk] = []
        if "policy" in roads:
            date = order.bought if order else today            # the policy in force when they bought it
            query = rewrite(text, pinned)
            chunks = self.retrieve.run(query, "ar" if arabic else "en", date)
            trace.update(query=query, policy_date=date, sources=[c.id for c in chunks], scores=[c.score for c in chunks])
            if not chunks:
                return FIXED["unknown"][arabic]
        return self._write(text, arabic, memory, order, chunks, today, trace)

    def _write(self, text: str, arabic: bool, memory: Memory, order: Order | None, chunks: list[Chunk], today: str, trace: dict) -> str:
        facts = self._order_facts(order, arabic) if order else ""
        prompt = build_prompt(text, facts, chunks, memory, today)
        for _ in range(2):                                     # one retry, then a human
            try:
                answer, trace["model"] = self.gateway.complete(SYSTEM, prompt)
            except ModelUnavailable:
                trace["model"] = "none: showing the policy text"
                return excerpt(facts, chunks)
            trace["problems"] = output_guard(answer, chunks)
            if not trace["problems"]:
                return answer
        return FIXED["human"][arabic]

    @staticmethod
    def _order_facts(order: Order, arabic: bool) -> str:
        if arabic:
            return f"الطلب {order.id}: {ARABIC[order.item]}، الحالة: {ARABIC[order.status]}، تاريخ الشراء: {order.bought}."
        return f"Order {order.id} ({order.item}) is {order.status}. You bought it on {order.bought}."


def build_prompt(text: str, facts: str, chunks: list[Chunk], memory: Memory, today: str) -> str:
    sources = "\n".join(f"[{c.id}] {c.text}" for c in chunks)
    recent = "\n".join(f"Customer: {q}\nSanad: {a}" for q, a in memory.recent)
    parts = {"SOURCES": sources, "ORDER": facts, "TODAY": today, "EARLIER": memory.summary, "RECENT TURNS": recent, "QUESTION": text}
    return "\n\n".join(f"{name}:\n{value}" for name, value in parts.items() if value)


def excerpt(facts: str, chunks: list[Chunk]) -> str:
    """No model available: show the facts and the best matching clauses as they are written."""
    close = [c for c in chunks if c.score >= 0.85 * chunks[0].score][:2]
    return " ".join([facts] * bool(facts) + [f"{c.body} [{c.id}]" for c in close])
