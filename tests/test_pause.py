from helpers import make_graph, make_tool, many
from langgraph.types import Command

from src.schemas import ParsedRequest


def fake_parse(text):
    if text.startswith("Data Analyst"):
        return ParsedRequest(role="Data Analyst", location="Bangalore", country="in", is_clear=True)
    if "Answer:" in text:
        return ParsedRequest(role="Civil Engineer", location="Texas", country="us", is_clear=True)
    return ParsedRequest(role="Engineer", location="Texas", country="us", is_clear=False,
                         questions=["Which kind of engineer?"])


def never_clear(text):
    return ParsedRequest(role="Engineer", location="Texas", country="us", is_clear=False,
                         questions=["Which kind of engineer?"])


def config(name):
    return {"configurable": {"thread_id": name}}


def fake_tool():
    tool, _ = make_tool(lambda days: many(20))
    return tool


def test_clear_request_skips_the_pause():
    graph = make_graph(fake_parse, fake_tool())
    graph.invoke({"request": "Data Analyst, Bangalore"}, config("a"))
    snapshot = graph.get_state(config("a"))
    assert snapshot.next == ()
    assert snapshot.values["plan"]["country"] == "in"


def test_ambiguous_request_pauses_and_resumes_on_the_same_thread():
    graph = make_graph(fake_parse, fake_tool())
    graph.invoke({"request": "Engineer, Texas"}, config("b"))
    snapshot = graph.get_state(config("b"))
    assert snapshot.next == ("ask_user",)
    assert snapshot.tasks[0].interrupts[0].value["questions"] == ["Which kind of engineer?"]

    graph.invoke(Command(resume=["civil"]), config("b"))
    snapshot = graph.get_state(config("b"))
    assert snapshot.next == ()
    assert snapshot.values["role"] == "Civil Engineer"
    assert snapshot.values["qa"] == ["Question: Which kind of engineer? Answer: civil"]


def test_vague_answers_stop_after_two_rounds_and_say_so():
    graph = make_graph(never_clear, fake_tool())
    graph.invoke({"request": "Engineer, Texas"}, config("c"))
    graph.invoke(Command(resume=["any"]), config("c"))
    graph.invoke(Command(resume=["whatever"]), config("c"))
    snapshot = graph.get_state(config("c"))
    assert snapshot.next == ()
    assert snapshot.values["ask_rounds"] == 2
    assert "Still unclear" in snapshot.values["notes"][0]