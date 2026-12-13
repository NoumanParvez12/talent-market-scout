from typing import TypedDict


class ScoutState(TypedDict, total=False):
    request: str          # what the user typed
    role: str             # job title, for example "Data Analyst"
    location: str         # place as the user wrote it
    country: str          # Adzuna country code, for example "in" or "us"
    seniority: str        # optional detail
    remote: str           # optional detail
    clear: bool           # True when no question is needed
    questions: list[str]  # the 1-3 questions shown to the user
    qa: list[str]         # questions asked with the answers, in text form
    ask_rounds: int       # how many times we paused to ask
    plan: dict            # the search plan
    notes: list[str]      # assumptions made during the run
    error: str            # set when the run cannot continue
    postings: list[dict]     # postings kept after cleaning, in our own format
    total_matching: int      # how many postings Adzuna says match in total
    fetch_log: list[str]     # one line per search call
    counts: dict             # fetched, relevant, recent, unique
    retries: int             # how many times we broadened
    skills: list[list[str]]  # skills found per posting, same order as postings
    skills_covered: int      # postings whose batch was extracted successfully
    stats: dict              # numbers computed in code
    insights: list[dict]     # findings with confidence tags
    brief: dict              # the final brief
    markdown: str            # the brief as readable text