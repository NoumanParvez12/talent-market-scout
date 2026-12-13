from helpers import FakeToolModel, make_graph, make_tool, many

from src.schemas import ParsedRequest


def clear_parse(text):
    return ParsedRequest(role="Data Analyst", location="Bangalore", country="in", is_clear=True)


def run(graph, name):
    config = {"configurable": {"thread_id": name}}
    graph.invoke({"request": "Data Analyst, Bangalore"}, config)
    return graph.get_state(config).values


def test_full_run_makes_a_valid_brief():
    tool, _ = make_tool(lambda days: many(20))
    values = run(make_graph(clear_parse, tool), "a1")
    brief = values["brief"]
    assert brief["hiring_outlook"] in ["Favourable", "Competitive", "Hard to fill"]
    assert len(brief["insights"]) >= 4
    for insight in brief["insights"]:
        assert insight["confidence"] in ["High", "Medium", "Low"]
    assert brief["recommendations"]["top_skills"][0] == "Python"
    assert any("Adzuna" in note for note in brief["run_notes"])
    assert "# Market brief" in values["markdown"]


def test_more_than_200_postings_are_analysed_in_batches():
    tool, _ = make_tool(lambda days: many(230))
    model = FakeToolModel()
    values = run(make_graph(clear_parse, tool, model), "a2")
    assert model.skill_calls == 10
    assert values["skills_covered"] == 230


def test_no_postings_stops_with_a_clear_message_and_no_brief():
    tool, _ = make_tool(lambda days: [])
    values = run(make_graph(clear_parse, tool), "a3")
    assert "No postings" in values["error"]
    assert "brief" not in values


def test_failed_skill_extraction_is_reported_and_the_brief_is_still_written():
    tool, _ = make_tool(lambda days: many(20))
    model = FakeToolModel(fail_skills=True)
    values = run(make_graph(clear_parse, tool, model), "a4")
    assert values["skills_covered"] == 0
    assert any("Skills could not be extracted" in note for note in values["notes"])
    assert values["brief"]["recommendations"]["top_skills"] == []