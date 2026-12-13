import argparse
import json
import uuid
from pathlib import Path

from langgraph.types import Command

from src.graph import build_graph
from src.jobs_api import reset_budget
from src.llm import get_chat_model, get_parser


def save_outputs(folder_name, state):
    folder = Path(folder_name)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "brief.json").write_text(json.dumps(state["brief"], indent=2), encoding="utf-8")
    (folder / "brief.md").write_text(state["markdown"], encoding="utf-8")
    if len(state["qa"]) == 0:
        questions = "No questions were asked."
    else:
        questions = "\n".join(state["qa"])
    (folder / "questions.txt").write_text(questions, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("request", nargs="+")
    parser.add_argument("--save", default="")
    args = parser.parse_args()

    reset_budget(max_live_calls=4)
    graph = build_graph(get_parser(), get_chat_model())
    config = {"configurable": {"thread_id": uuid.uuid4().hex}}

    graph.invoke({"request": " ".join(args.request)}, config)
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
    print(state["markdown"])
    if args.save != "":
        save_outputs(args.save, state)
        print("\nSaved to", args.save)


if __name__ == "__main__":
    main()