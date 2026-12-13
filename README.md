# Talent Market Scout

A human-in-the-loop agent, built with LangGraph and LangChain, that turns a hiring request ("Data Analyst, Bangalore") into an evidence-backed market brief: how many jobs are open, what they pay, which skills employers ask for, and how hard the role looks to hire. Job data comes from The Adzuna API.

## How it works

```mermaid
flowchart TD
    A[intake] --> B[parse request]
    B -->|clear| E[plan search]
    B -->|unclear, fewer than 2 rounds| C[ask_user: pause with interrupt]
    C -->|resume with answers| B
    B -->|still unclear after 2 rounds| E
    E -->|no role or country| X[stop with a message]
    E --> F[fetch: model calls the search_jobs tool]
    F --> G[clean: relevance, date window, dedupe]
    G -->|fewer than 15 postings, retries left| H[broaden]
    H --> F
    G -->|enough, or 2 retries used| I[finish fetch]
    I -->|no postings| X
    I --> J[extract skills in batches of 25]
    J --> K[compute statistics in code]
    K --> L[write brief: Pydantic output]
```

The two routing decisions are conditional edges in `src/graph.py`:
- `route_after_parse`: is the request clear? If not, pause and ask (at most 2 rounds), then continue with what we have and say so in the run notes.
- `route_after_clean`: are there at least 15 relevant, recent, unique postings? If not, broaden and fetch again (at most 2 times): retry 1 widens the date window to 90 days, retry 2 to 180 days and the whole country. After that the run continues and the brief says so.

### State (`src/state.py`)
A typed `ScoutState` holds: the request and the parsed role, location, country, seniority and remote fields; whether it is clear, the questions, and the question-and-answer log; the search plan; the kept postings with their counts; the number of retries; skills per posting; the computed statistics; the insights; and the final brief. Each node returns only the fields it changes.

### Human in the loop
`ask_user` calls `interrupt()` with the questions. The graph is compiled with a checkpointer (`InMemorySaver`), so the paused run waits on its `thread_id`. `src/run.py` shows the questions, reads the answers, and resumes the same thread with `Command(resume=answers)`. When the node restarts, the parse step runs again with the answers added to the request text.

### Tool calling
`src/tools.py` exposes the Adzuna search as a LangChain `@tool`. The model is bound to it and chooses the job title variants to search. The code fixes the location, country and date window from the plan, so broadening is predictable. If the model makes no tool call, the code searches with the plan directly and notes it.

### Analysis
The LLM only extracts skills from posting excerpts, in batches of 25 (so more than 200 postings split automatically). All counting is code: posting counts, recency, top employers, pay quartiles, skill counts (each skill counted once per posting, with spelling variants merged through a small alias table). The LLM then writes the summary and outlook from those computed facts. Every insight carries a confidence tag and the number of postings behind it.

Confidence thresholds (my choice): High at 30 or more postings, Medium at 10 to 29, Low under 10. Insights about employers, pay disclosure and skills are capped at Medium, because the postings are one page of search results and not a random sample, and skills come from short excerpts.

### Output
`brief.json` (a validated Pydantic `Brief`) and `brief.md`, plus the questions asked, saved with `--save`.

## Setup

Requires Python 3.12 or newer (developed on 3.14) and [uv](https://docs.astral.sh/uv/).

```powershell
git clone https://github.com/NoumanParvez12/talent-market-scout.git
cd talent-market-scout
uv sync
copy .env.example .env
```

Fill in `.env` (never commit it):
- `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`: free keys from developer.adzuna.com
- `GROQ_API_KEY`: a Groq key. The default model is `openai/gpt-oss-120b`; set `GROQ_MODEL` to change it.

## Run

```powershell
uv run python -m src.run "Data Analyst, Bangalore" --save samples/my_run
uv run python -m src.run "Engineer, Texas"
```

A clear request goes straight through. An ambiguous one pauses and asks you 1 to 3 questions in the terminal, then continues when you answer.

## Tests

```powershell
uv run python -m pytest
```

16 tests, no network or API keys needed (fake model, fake tool). They cover the pause and resume, the two-round limit, the fetch-clean-broaden loop, dedupe and date filtering, a missing tool call, a failing search, batching over 200 postings, a failed skill extraction, and the pay and skill statistics.

## Samples

- `samples/clear_data_analyst_bangalore/`: a clear request that goes straight through.

Each folder has the brief (JSON and Markdown) and the questions the agent asked.

## API limits and cost control

The Adzuna key used for development allows 25 calls a month. The tool therefore saves every response on disk (`cache/`, not committed), caps live calls per run (default 4), waits between live calls, and returns a clear error when a search fails or the budget is spent. Model responses are cached too. The brief's run notes say how many postings came from which search.

## Known limitations

- Only the first page of results (up to 50 postings) is fetched, so the analysis covers a sample of what Adzuna lists as matching. The batching path for more than 200 postings is tested with generated data, not live data.
- Descriptions from Adzuna are cut at about 500 characters, so skill counts are lower bounds.
- Pay is assumed to be annual in the country's currency and is taken as the midpoint of each posted range. Ranges wider than 4x and, for India, pay below INR 150,000 are skipped as data errors; these thresholds are my assumptions. Only a small share of postings state a salary, so pay findings usually get a Low or Medium tag.
- The hiring outlook is a judgement from demand signals only. Adzuna has no candidate supply data.
- "Relevant" means the last word of the role appears in the title, which keeps related titles (for example "Marketing Analyst" for "Data Analyst").
- Skill merging uses a small alias table plus a prompt asking for canonical names. Variants outside it are counted separately.
- The number check on the summary only tests that numbers appear in the facts, not that they keep their meaning.
- Checkpoints are in memory, so a paused run is lost if the process exits.

## Credits and notes

Job data: The Adzuna API (https://www.adzuna.com). Built with LangGraph, LangChain, Pydantic and Groq. I used an AI assistant while building this and can explain every part of the code.

`scripts/` holds one-off exploration scripts for the API response format. The probe scripts spend live Adzuna calls.