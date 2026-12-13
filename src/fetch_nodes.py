from datetime import datetime, timedelta, timezone

from langchain_core.messages import HumanMessage, SystemMessage

MIN_POSTINGS = 15  # below this, no insight could reach Medium confidence
MAX_RETRIES = 2

FETCH_SYSTEM = """You gather job postings with the search_jobs tool.
Call the tool once for the main job title. You may add one more call for a close variant of the title (maximum 2 calls).
Use the location, country and max_days_old from the plan. Always use page 1."""


def make_fetch_node(chat_model, tool):
    model = chat_model.bind_tools([tool])

    def fetch(state):
        plan = state["plan"]
        notes = list(state["notes"])
        log = []
        reply = model.invoke([SystemMessage(content=FETCH_SYSTEM), HumanMessage(content="Plan: " + str(plan))])
        calls = list(reply.tool_calls)
        if len(calls) == 0:
            notes.append("The model made no tool call, so I searched with the plan directly.")
            calls = [{"name": tool.name, "args": {"what": plan["titles"][0]}}]

        postings = []
        total = 0
        for call in calls[:2]:
            args = dict(call["args"])
            # The model chooses the title variants. We fix the rest so broadening is reliable.
            args["where"] = plan["location"]
            args["country"] = plan["country"]
            args["max_days_old"] = plan["max_days_old"]
            args["page"] = 1
            result = tool.invoke(args)
            log.append(args["what"] + ": " + str(len(result["postings"])) + " postings from " + result["source"])
            if result["error"] != "":
                notes.append("Search problem: " + result["error"])
            postings = postings + result["postings"]
            if result["total_matching"] > total:
                total = result["total_matching"]
        return {"postings": postings, "total_matching": total, "fetch_log": log, "notes": notes}

    return fetch


def clean(state):
    plan = state["plan"]
    head_word = plan["titles"][0].lower().split()[-1]  # "analyst" in "data analyst"
    cutoff = datetime.now(timezone.utc) - timedelta(days=plan["max_days_old"])
    counts = {"fetched": len(state["postings"])}

    relevant = []
    for posting in state["postings"]:
        if head_word in posting["title"].lower():
            relevant.append(posting)
    counts["relevant"] = len(relevant)

    recent = []
    for posting in relevant:
        created = datetime.fromisoformat(posting["created"].replace("Z", "+00:00"))
        if created >= cutoff:
            recent.append(posting)
    counts["recent"] = len(recent)

    newest = {}
    for posting in recent:
        key = posting["title"].strip().lower() + "|" + posting["company"].strip().lower()
        if key not in newest:
            newest[key] = posting
        elif posting["created"] > newest[key]["created"]:
            newest[key] = posting
    unique = list(newest.values())
    counts["unique"] = len(unique)
    return {"postings": unique, "counts": counts}


def route_after_clean(state):
    if len(state["postings"]) >= MIN_POSTINGS:
        return "done"
    if state["retries"] >= MAX_RETRIES:
        return "done"
    return "broaden"


def broaden(state):
    plan = dict(state["plan"])
    notes = list(state["notes"])
    retries = state["retries"] + 1
    found = str(len(state["postings"]))
    if retries == 1:
        plan["max_days_old"] = 90
        notes.append("Only " + found + " postings, so I widened the date window to 90 days.")
    else:
        plan["max_days_old"] = 180
        plan["location"] = ""
        notes.append("Still only " + found + " postings, so I widened to 180 days and the whole country.")
    return {"plan": plan, "retries": retries, "notes": notes}


def finish_fetch(state):
    notes = list(state["notes"])
    found = len(state["postings"])
    if found < MIN_POSTINGS:
        notes.append("Fewer than " + str(MIN_POSTINGS) + " postings after broadening. Continuing with "
                     + str(found) + ", so every insight is thin.")
    if found == 0:
        return {"notes": notes, "error": "No postings were found for this role and location, so I cannot write a brief."}
    return {"notes": notes}