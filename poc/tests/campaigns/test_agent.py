import pytest

from sanad.campaigns.adapters.demo_data import DemoAudience, DemoCatalogue, DemoManagers
from sanad.campaigns.adapters.offline_planner import OfflinePlanner
from sanad.campaigns.adapters.session_repository import SqlSessionRepository
from sanad.campaigns.application.agent import MAX_STEPS, CampaignAgent
from sanad.campaigns.application.tools import build_toolbox
from sanad.campaigns.domain.rules import NotAllowed
from sanad.shared.llm.gateway import LLMGateway
from sanad.shared.llm.models import ModelTurn, ToolCall


def agent(model=None, path=":memory:"):
    return CampaignAgent(LLMGateway([model or OfflinePlanner()]), build_toolbox(DemoCatalogue(), DemoAudience()), SqlSessionRepository(path), DemoManagers())


class Scripted:
    """Plays fixed model turns, and remembers what it was sent."""
    name = "scripted"

    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []

    def next_turn(self, messages, tools):
        self.seen.append(messages)
        return self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]


def test_a_campaign_is_built_over_several_turns():
    a = agent()
    id = a.start("m1").id
    assert "Which customers" in a.turn(id, "m1", "Promote our headphones before the holidays").text
    reply = a.turn(id, "m1", "loyal customers with 10% off")
    session = reply.session
    assert reply.tools_used == ["update_brief", "find_products", "save_draft"]
    assert session.draft.version == 1 and session.draft.products == ["AUD-101", "AUD-102"] and session.draft.audience == 4200
    session = a.turn(id, "m1", "leave out AUD-102 and include SKU-4471").session
    assert session.draft.version == 2 and session.draft.products == ["AUD-101", "SKU-4471"]
    assert session.brief.discount == 10                       # earlier decisions are kept


def test_a_session_survives_a_restart(tmp_path):
    path = str(tmp_path / "c.db")
    id = agent(path=path).start("m1").id
    agent(path=path).turn(id, "m1", "Promote headphones")
    assert agent(path=path).open(id, "m1").brief.goal == "Promote headphones"


def test_the_model_cannot_override_the_manager():
    a = agent(Scripted(ModelTurn(calls=[ToolCall("save_draft", {"products": ["AUD-101", "AUD-102", "COF-201"], "message_ar": "x", "message_en": "x"})]), ModelTurn("done")))
    session = a.start("m1")
    session.brief.segment, session.brief.must_leave_out = "loyal", ["AUD-102"]
    a.sessions.save(session)
    assert a.turn(session.id, "m1", "go").session.draft.products == ["AUD-101"]        # left-out and other-category items are gone


def test_there_is_no_tool_to_send_or_approve():
    a = agent(Scripted(ModelTurn(calls=[ToolCall("send_campaign", {}), ToolCall("approve", {})]), ModelTurn("done")))
    assert set(a.toolbox.tools) == {"update_brief", "find_products", "count_audience", "save_draft"}
    a.turn(a.start("m1").id, "m1", "send it now")
    assert "There is no tool called send_campaign" in str(a.gateway.hosts[0].seen[1])


def test_bad_arguments_do_not_crash_the_turn():
    bad = [ToolCall("update_brief", {"discount": "lots"}), ToolCall("update_brief", {"must_include": 5}), ToolCall("save_draft", {"products": 7})]
    assert agent_turn(Scripted(ModelTurn(calls=bad), ModelTurn("ok"))) == "ok"


def agent_turn(model):
    a = agent(model)
    return a.turn(a.start("m1").id, "m1", "hello").text


def test_a_looping_model_is_stopped():
    model = Scripted(ModelTurn(calls=[ToolCall("find_products", {})]))
    assert "too many steps" in agent_turn(model) and len(model.seen) == MAX_STEPS


def test_managers_only_see_their_own_campaigns():
    a = agent()
    id = a.start("m1").id
    with pytest.raises(NotAllowed):
        a.open(id, "m2")


def test_tools_reject_fields_they_do_not_know():
    a = agent(Scripted(ModelTurn(calls=[ToolCall("find_products", {"words": "", "category": "grocery"})]), ModelTurn("done")))
    a.turn(a.start("m1").id, "m1", "show me groceries")
    assert "Wrong input: category" in str(a.gateway.hosts[0].seen[1])
