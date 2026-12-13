from helpers import FakeToolModel, make_graph, make_tool, many, posting

from src.schemas import ParsedRequest


def clear_parse(text):
    return ParsedRequest(role="Data Analyst", location="Bangalore", country="in", is_clear=True)


def run(graph, name):
    config = {"configurable": {"thread_id": name}}
    graph.invoke({"request": "Data Analyst, Bangalore"}, config)
    return graph.get_state(config).values


def test_enough_postings_means_no_retry():
    tool, calls = make_tool(lambda days: many(20))
    values = run(make_graph(clear_parse, tool), "t1")
    assert values["retries"] == 0
    assert len(values["postings"]) == 20
    assert calls == [30]


def test_too_few_postings_broadens_twice_then_continues_and_says_so():
    sizes = {30: 3, 90: 8, 180: 12}
    tool, calls = make_tool(lambda days: many(sizes[days]))
    values = run(make_graph(clear_parse, tool), "t2")
    assert values["retries"] == 2
    assert calls == [30, 90, 180]
    assert len(values["postings"]) == 12
    assert any("Fewer than 15" in note for note in values["notes"])


def test_broadening_stops_as_soon_as_there_are_enough():
    sizes = {30: 3, 90: 20, 180: 20}
    tool, calls = make_tool(lambda days: many(sizes[days]))
    values = run(make_graph(clear_parse, tool), "t3")
    assert values["retries"] == 1
    assert calls == [30, 90]


def test_wrong_titles_old_postings_and_duplicates_are_removed():
    mixed = [
        posting("Data Analyst", "A", days_ago=5),
        posting("Data Analyst", "A", days_ago=2),
        posting("Data Engineer", "B", days_ago=2),
        posting("Data Analyst", "C", days_ago=200),
        posting("Senior Data Analyst", "D", days_ago=3),
    ]
    tool, _ = make_tool(lambda days: mixed)
    values = run(make_graph(clear_parse, tool), "t4")
    assert values["counts"] == {"fetched": 5, "relevant": 4, "recent": 3, "unique": 2}
    kept = sorted(p["company"] for p in values["postings"])
    assert kept == ["A", "D"]


def test_no_tool_call_falls_back_to_a_direct_search():
    tool, calls = make_tool(lambda days: many(20))
    values = run(make_graph(clear_parse, tool, FakeToolModel(makes_call=False)), "t5")
    assert len(values["postings"]) == 20
    assert any("no tool call" in note for note in values["notes"])


def test_a_failing_search_does_not_crash_the_run():
    tool, _ = make_tool(lambda days: [], error="Live call limit for this run reached")
    values = run(make_graph(clear_parse, tool), "t6")
    assert values["postings"] == []
    assert any("Live call limit" in note for note in values["notes"])
    assert any("Fewer than 15" in note for note in values["notes"])