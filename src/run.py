import sys
import uuid

from langgraph.types import Command

from src.graph import build_graph
from src.jobs_api import reset_budget
from src.llm import get_chat_model, get_parser


def main():
    request = " ".join(sys.argv[1:])
    reset_budget(max_live_calls=4)
    graph = build_graph(get_parser(), get_chat_model())
    config = {"configurable": {"thread_id": uuid.uuid4().hex}}

    graph.invoke({"request": request}, config)
    snapshot = graph.get_state(config)
    while snapshot.next:
        questions = snapshot.tasks[0].interrupts[0].value["questions"]
        answers = []
        for question in questions:
            answers.append(input(question + " "))
        graph.invoke(Command(resume=answers), config)
        snapshot = graph.get_state(config)

    state = snapshot.values
    if state.get("error"):
        print("Stopped:", state["error"])
        return
    print("Plan:", state["plan"])
    print("Postings kept:", len(state["postings"]), "| counts:", state["counts"],
          "| Adzuna total:", state["total_matching"])
    print("Fetch log:", state["fetch_log"])
    for note in state["notes"]:
        print("-", note)


if __name__ == "__main__":
    main()