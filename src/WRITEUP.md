# Talent Market Scout: write-up

## Architecture
The agent is a LangGraph `StateGraph` over a typed `ScoutState`. Each node returns only the fields it changes. Flow: intake, parse the request, (pause and ask if unclear), plan the search, fetch postings with a tool call, clean them, (broaden and refetch if too few), extract skills in batches, compute statistics, write the brief.

I split the work by what each part is good at. The LLM does the language tasks: reading the request, choosing title variants for the search tool, listing the skills in each posting, and writing the summary and outlook. Plain code does everything numerical (counts, recency, pay quartiles, skill frequencies, confidence tags), so every number in the brief traces to postings. The summary is written from a list of computed facts, and the model is told not to calculate new numbers. Output is validated Pydantic models (`ParsedRequest`, `SkillsBatch`, `BriefText`, `Brief`), saved as JSON and Markdown.

The two routing decisions are conditional edges. `route_after_parse` asks if the request is clear. `route_after_clean` asks if there are at least 15 relevant, recent, unique postings, and if not, broadens (90 days, then 180 days and the whole country) at most twice. I chose 15 because below that no finding can reach Medium confidence. Confidence is High at 30 or more postings, Medium at 10 to 29, Low below that, and insights about employers, pay disclosure and skills are capped at Medium because the postings are one page of results, not a random sample.

## Human in the loop
`ask_user` calls `interrupt()` with 1 to 3 questions. The graph has an `InMemorySaver` checkpointer, so the paused run waits on its `thread_id`. The runner shows the questions, collects answers, and resumes the same thread with `Command(resume=answers)`. The node restarts from its first line, and the parse step reruns with the answers appended to the request. A vague answer can ask again, but after two rounds the run continues and the run notes say so. Tests cover a clear request that skips the pause, a pause that resumes on the same thread, and the two-round limit. In the Texas sample, the agent asked the type of engineer, the seniority and on-site or remote, and the brief records all three answers.

## Failure modes (what it gets wrong)
- **Collected answers that are not used.** Seniority and on-site/remote are asked about but not applied, because Adzuna is queried by title and place only. The run notes say so, but the agent still asks questions it cannot fully act on.
- **A bug I found in my own output.** My first Texas brief said 100% of postings state a salary. Adzuna marks salaries it estimated itself with a flag, and I was counting them as posted pay. I now exclude them (23 of 29 in the Texas sample), so 6 of 29 (21%) state a salary.
- **A sample, not the market.** I fetch one page (up to 50 postings), so the Bangalore brief covers 47 of 211 matches and the Texas brief 29 of 3,998. The batching path for more than 200 postings is tested with generated postings, not live data, because my free key allows only 25 calls a month.
- **Deduplication may merge real postings.** I dedupe on title and company, not location, and 50 Texas postings became 29. I did not measure how many of the removed ones were in different cities.
- **Skills come from 500-character excerpts**, so counts are lower bounds (SQL appears in 4 of 47 Bangalore postings, which matched a plain text search). Merging spelling variants uses a small alias table plus a prompt asking for canonical names, so variants outside it count separately. I also did not inspect whether repeated listings from one employer inflate the Texas skill counts.
- **The hiring outlook is a judgement.** Adzuna has no candidate supply data, so the model labels the market from demand signals, and its one-line reasons are only loosely tied to the three definitions. The number check on the summary only tests that numbers appear in the facts, not that they keep their meaning.
- **Crude relevance.** A posting is relevant if the last word of the role appears in its title.
- **Free-tier limits** shaped the work: responses are cached on disk and live Adzuna calls are capped per run.

## What's next
- Fetch more pages within the call budget, and add location to the dedupe key.
- Pass seniority and remote into the search or filter the postings on them.
- A second pause where the user approves or edits the search plan before fetching.
- Check skill extraction and the outlook against hand-labelled examples.
- A small web UI for the pause, and a persistent checkpointer so paused runs survive a restart.

I used an AI assistant while building this and can explain each part of the code.