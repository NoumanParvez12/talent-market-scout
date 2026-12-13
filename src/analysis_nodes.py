import json
import re
import time
from datetime import date

from langchain_core.messages import HumanMessage, SystemMessage

from src.llm_cache import cached_call
from src.report import to_markdown
from src.schemas import Brief, BriefText, Insight, Recommendations, SkillsBatch
from src.stats import CURRENCY, build_insights, compute_stats, confidence

BATCH_SIZE = 25
MAX_ANALYSED = 300
RETRY_WAIT = 20

SKILLS_SYSTEM = """You read short job posting excerpts and list the skills each one asks for.
Each posting starts with its number in square brackets.
For every posting return its number and a list of skills, tools and technologies written in the text
(for example python, sql, power bi, excel). Use short names. Only include skills that appear in the text.
If a posting names no skills, return an empty list. Do not guess.
Use the common full name of each skill, written the same way every time:
PostgreSQL (not Postgres), Excel (not MS Excel or Advanced Excel), Power BI (not PowerBI), Python (not Python3), SQL Server (not MSSQL).
Do not combine two skills in one entry. Write "Python" and "SQL" as two separate skills."""

BRIEF_SYSTEM = """You write the text for a short market brief about one role and location.
You receive a list of facts, each already computed from real postings.
- Use only numbers that appear in the facts, and keep each number with the meaning the fact gives it.
- Do not calculate new numbers, percentages or ratios. Do not mention how many skills there are.
- summary: 2 or 3 sentences that describe what the facts show. Do not call demand strong or weak, and do not
  use other judgement words. Judgement belongs only in the outlook.
- suggested_title: the job title to advertise.
- outlook: exactly one of Favourable, Competitive, Hard to fill.
  We see demand only, not candidate supply. Many postings from many employers and few disclosed salaries
  point to Competitive or Hard to fill. Few postings point to Favourable.
- outlook_reason: one full sentence that says why the outlook fits, using numbers copied from the facts.
- Do not describe patterns that the facts do not state. Say "some employers have several postings" only if a fact lists them."""

def split_into_batches(items, size):
    batches = []
    for start in range(0, len(items), size):
        batches.append(items[start:start + size])
    return batches


def build_batch_text(batch):
    lines = []
    for position in range(len(batch)):
        posting = batch[position]
        lines.append("[" + str(position) + "] " + posting["title"] + ": " + posting["description"])
    return "\n".join(lines)


def ask_model(structured_model, system, text):
    for attempt in range(3):
        try:
            return cached_call(system + text, lambda: structured_model.invoke(
                [SystemMessage(content=system), HumanMessage(content=text)]).model_dump())
        except Exception:  # noqa: BLE001  deliberate: retry a failed call, then skip it instead of crashing
            time.sleep(RETRY_WAIT * (attempt + 1))
    return None


def numbers_in(text):
    found = set()
    for number in re.findall(r"\d[\d,]*\.?\d*", text):
        found.add(number.replace(",", "").rstrip("."))
    return found


def make_extract_skills_node(chat_model):
    extractor = chat_model.with_structured_output(SkillsBatch)

    def extract_skills(state):
        postings = state["postings"][:MAX_ANALYSED]
        notes = list(state["notes"])
        if len(state["postings"]) > MAX_ANALYSED:
            notes.append("Only the first " + str(MAX_ANALYSED) + " of " + str(len(state["postings"]))
                         + " postings were analysed, to limit cost.")
        skills = []
        for posting in postings:
            skills.append([])
        covered = 0
        batches = split_into_batches(postings, BATCH_SIZE)
        for batch_number in range(len(batches)):
            batch = batches[batch_number]
            result = ask_model(extractor, SKILLS_SYSTEM, build_batch_text(batch))
            if result is None:
                notes.append("Skills could not be extracted for batch " + str(batch_number + 1)
                             + " (" + str(len(batch)) + " postings).")
                continue
            covered += len(batch)
            for item in result["items"]:
                position = item["index"]
                if 0 <= position < len(batch):
                    skills[batch_number * BATCH_SIZE + position] = item["skills"]
        return {"postings": postings, "skills": skills, "skills_covered": covered, "notes": notes}

    return extract_skills


def compute_stats_node(state):
    stats = compute_stats(state["postings"], state["skills"], state["skills_covered"],
                          state["country"], state["total_matching"])
    return {"stats": stats, "insights": build_insights(stats, state["country"])}


def build_run_notes(state):
    stats = state["stats"]
    counts = state["counts"]
    currency = CURRENCY.get(state["country"], "")
    notes = []
    for pair in state["qa"]:
        notes.append("Asked and answered: " + pair)
    for line in state["fetch_log"]:
        notes.append("Search: " + line)
    notes.append("Postings: " + str(counts["fetched"]) + " fetched, " + str(counts["relevant"])
                 + " with the role word in the title, " + str(counts["recent"]) + " inside the date window, "
                 + str(counts["unique"]) + " unique; " + str(stats["analysed"]) + " analysed.")
    notes.append("Only the first page of Adzuna results (up to 50 postings) was fetched, so the analysis covers "
                 + str(stats["analysed"]) + " of the " + str(stats["adzuna_total"])
                 + " postings Adzuna lists as matching.")
    for note in state["notes"]:
        notes.append(note)

    unused = []
    if state.get("seniority"):
        unused.append("seniority")
    if state.get("remote"):
        unused.append("remote or on-site")
    if len(unused) > 0:
        notes.append("Answers recorded but not used to filter the search, because Adzuna is queried by title and "
                     "place only: " + ", ".join(unused) + ".")

    notes.append("Pay is assumed to be annual in " + currency + ". Ranges wider than 4x, or below the floor for "
                 "the country, were skipped: " + str(stats["pay"]["skipped"]) + ". Adzuna-estimated salaries "
                 "were excluded: " + str(stats["pay"]["estimated"]) + ".")
    notes.append("Skills come from short description excerpts (about 500 characters), so counts are lower bounds.")
    notes.append("The hiring outlook is a judgement from demand signals only, because Adzuna has no data on "
                 "candidate supply.")
    notes.append("Job data: The Adzuna API (https://www.adzuna.com).")
    notes.append("Run date: " + str(date.today()) + ". Posting ages are measured against this date.")
    return notes


def make_write_brief_node(chat_model):
    writer = chat_model.with_structured_output(BriefText)

    def write_brief(state):
        stats = state["stats"]
        notes = build_run_notes(state)
        currency = CURRENCY.get(state["country"], "")

        facts = []
        for item in state["insights"]:
          facts.append("- " + item["text"])
        user_text = "Role: " + state["role"] + "\nLocation: " + state["location"] + "\nFacts:\n" + "\n".join(facts)
        result = ask_model(writer, BRIEF_SYSTEM, user_text)
        if result is None:
            sentences = []
            for insight in state["insights"][:3]:
                sentences.append(insight["text"])
            text = BriefText(summary=" ".join(sentences), suggested_title=state["role"], outlook="Competitive",
                             outlook_reason="Default value: the model could not be reached, so this was not assessed.")
            notes.append("The model could not write the summary, so it is a plain list of findings and the "
                         "hiring outlook is a default, not an assessment.")
        else:
            text = BriefText(**result)
            unknown = numbers_in(text.summary + " " + text.outlook_reason) - numbers_in(user_text)
            if len(unknown) > 0:
                notes.append("Check: these numbers in the text are not in the statistics: "
                             + ", ".join(sorted(unknown)))

        summary = stats["pay"]["summary"]
        if summary is None:
            salary_band = "Not enough usable pay data"
        else:
            used = stats["pay"]["used"]
            salary_band = (currency + " " + format(summary["p25"], ",") + " to " + format(summary["p75"], ",")
                           + " per year (median " + format(summary["median"], ",") + "), from "
                           + str(used) + " postings with pay (confidence: " + confidence(used) + ")")
        top_skills = []
        for skill in stats["top_skills"]:
            if skill["postings"] >= 2 and len(top_skills) < 5:
                top_skills.append(skill["skill"])
        insights = []
        for item in state["insights"]:
            insights.append(Insight(**item))

        brief = Brief(
            role=state["role"],
            location=state["location"],
            summary=text.summary,
            insights=insights,
            recommendations=Recommendations(job_title=text.suggested_title, salary_band=salary_band,
                                            top_skills=top_skills),
            hiring_outlook=text.outlook,
            outlook_reason=text.outlook_reason,
            run_notes=notes,
        )
        return {"brief": brief.model_dump(), "markdown": to_markdown(brief)}

    return write_brief