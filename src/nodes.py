from langgraph.types import interrupt

MAX_ASK_ROUNDS = 2


def intake(state):
    request = state.get("request", "").strip()
    return {"request": request, "qa": [], "notes": [], "ask_rounds": 0,
            "retries": 0, "postings": [], "fetch_log": []}


def make_parse_node(parse_request):
    def parse(state):
        text = state["request"]
        for pair in state["qa"]:
            text = text + "\n" + pair
        if text.strip() == "":
            return {"clear": False, "questions": ["Which role are you hiring for, and where?"]}
        result = parse_request(text)
        return {
            "role": result.role,
            "location": result.location,
            "country": result.country.lower(),
            "seniority": result.seniority,
            "remote": result.remote,
            "clear": result.is_clear,
            "questions": result.questions[:3],
        }

    return parse


def ask_user(state):
    questions = state["questions"]
    answers = interrupt({"questions": questions})   # the run stops here until we resume
    qa = list(state["qa"])
    for i in range(len(questions)):
        answer = ""
        if i < len(answers):
            answer = answers[i]
        qa.append("Question: " + questions[i] + " Answer: " + answer)
    return {"qa": qa, "ask_rounds": state["ask_rounds"] + 1}


def plan_search(state):
    notes = list(state["notes"])
    if state["role"] == "" or state["country"] == "":
        return {"error": "I could not tell the role or the country, so I cannot search."}
    if not state["clear"]:
        notes.append("Still unclear after questions. Continuing with role=" + state["role"] + " and location=" + state["location"] + ".")
    plan = {
        "titles": [state["role"]],
        "location": state["location"],
        "country": state["country"],
        "max_days_old": 30,
        "target_postings": 100,
    }
    return {"plan": plan, "notes": notes}