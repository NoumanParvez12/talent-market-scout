import statistics
from collections import Counter
from datetime import datetime, timezone

from src.skills import count_skills, display_name

CURRENCY = {"in": "INR", "us": "USD", "gb": "GBP", "au": "AUD", "ca": "CAD", "de": "EUR",
            "fr": "EUR", "nl": "EUR", "pl": "PLN", "br": "BRL", "za": "ZAR"}
PAY_FLOOR = {"in": 150000}   # lowest annual pay we believe, per country (my assumption)
MAX_RANGE_RATIO = 4          # a range wider than this is treated as a data error


def confidence(n):
    if n >= 30:
        return "High"
    if n >= 10:
        return "Medium"
    return "Low"


def cap(level, maximum):
    order = ["Low", "Medium", "High"]
    if order.index(level) > order.index(maximum):
        return maximum
    return level


def age_in_days(created):
    moment = datetime.fromisoformat(created.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - moment).days


def pay_values(postings, country):
    floor = PAY_FLOOR.get(country, 0)
    values = []
    with_pay = 0
    estimated = 0
    skipped = 0
    for posting in postings:
        low = posting.get("salary_min")
        high = posting.get("salary_max")
        if not low and not high:
            continue
        if posting.get("salary_is_predicted") == "1":
            estimated += 1       # Adzuna's own estimate, not pay the employer disclosed
            continue
        with_pay += 1
        if not low:
            low = high
        if not high:
            high = low
        if high > low * MAX_RANGE_RATIO:
            skipped += 1
            continue
        middle = (low + high) / 2
        if middle < floor:
            skipped += 1
            continue
        values.append(middle)
    return values, with_pay, skipped, estimated


def pay_summary(values):
    if len(values) == 0:
        return None
    if len(values) >= 4:
        quartiles = statistics.quantiles(values, n=4, method="inclusive")
        low = quartiles[0]
        high = quartiles[2]
    else:
        low = min(values)
        high = max(values)
    return {"median": round(statistics.median(values)), "p25": round(low), "p75": round(high)}


def compute_stats(postings, skills, covered, country, total_matching):
    total = len(postings)

    ages = []
    for posting in postings:
        ages.append(age_in_days(posting["created"]))
    last_week = 0
    for age in ages:
        if age <= 7:
            last_week += 1
    median_age = 0
    if total > 0:
        median_age = statistics.median(ages)

    employers = Counter()
    for posting in postings:
        if posting["company"] != "":
            employers[posting["company"]] += 1
    top_employers = []
    for name, number in employers.most_common(5):
        if number >= 2:
            top_employers.append({"name": name, "postings": number})

        values, with_pay, skipped, estimated = pay_values(postings, country)
    share_with_pay = 0
    if total > 0:
        share_with_pay = round(100 * with_pay / total)

    top_skills = []
    for name, number in count_skills(skills).most_common(10):
        share = 0
        if covered > 0:
            share = round(100 * number / covered)
        top_skills.append({"skill": display_name(name), "postings": number, "share_percent": share})

    return {
        "analysed": total,
        "adzuna_total": total_matching,
        "posted_last_7_days": last_week,
        "median_age_days": median_age,
        "top_employers": top_employers,
        "pay": {"with_pay": with_pay, "share_with_pay": share_with_pay, "used": len(values),
        "skipped": skipped, "estimated": estimated, "summary": pay_summary(values)},
        "skills_covered": covered,
        "top_skills": top_skills,
    }


def build_insights(stats, country):
    currency = CURRENCY.get(country, "")
    pay = stats["pay"]
    insights = []

    # Demand. These numbers describe what we analysed and what Adzuna reports, so no cap.
    text = (str(stats["analysed"]) + " unique postings analysed. Adzuna lists " + str(stats["adzuna_total"])
            + " matching postings in the search window. " + str(stats["posted_last_7_days"])
            + " of the analysed postings were posted in the last 7 days (median age "
            + str(stats["median_age_days"]) + " days).")
    insights.append({"text": text, "confidence": confidence(stats["analysed"]),
                     "postings_behind": stats["analysed"]})

    # Employers. The postings are one page of results, not a random sample, so never High.
    if len(stats["top_employers"]) > 0:
        parts = []
        for employer in stats["top_employers"]:
            parts.append(employer["name"] + " (" + str(employer["postings"]) + ")")
        text = "Employers with more than one posting: " + ", ".join(parts) + "."
    else:
        text = "No employer has more than one posting in this sample."
    insights.append({"text": text, "confidence": cap(confidence(stats["analysed"]), "Medium"),
                     "postings_behind": stats["analysed"]})

        # Pay disclosure. Same cap as employers, for the same reason.
    text = (str(pay["with_pay"]) + " of " + str(stats["analysed"]) + " analysed postings ("
            + str(pay["share_with_pay"]) + "%) state a salary. " + str(pay["estimated"])
            + " more show only an Adzuna estimate, which is not counted as disclosed pay.")
    insights.append({"text": text, "confidence": cap(confidence(stats["analysed"]), "Medium"),
                     "postings_behind": stats["analysed"]})

    # Pay level. The tag follows the number of postings that had usable pay.
    summary = pay["summary"]
    if summary is None:
        insights.append({"text": "No usable pay data, so no salary range can be given.",
                         "confidence": "Low", "postings_behind": 0})
    else:
        text = ("Among " + str(pay["used"]) + " postings with usable pay, the median is " + currency + " "
                + format(summary["median"], ",") + " per year and the middle 50% is " + currency + " "
                + format(summary["p25"], ",") + " to " + format(summary["p75"], ",")
                + " (annual pay assumed, midpoint of each posted range).")
        insights.append({"text": text, "confidence": confidence(pay["used"]), "postings_behind": pay["used"]})

    # Skills. They come from short excerpts, so the counts are lower bounds and never High.
    if stats["skills_covered"] == 0 or len(stats["top_skills"]) == 0:
        insights.append({"text": "Skills could not be extracted for this run.", "confidence": "Low",
                         "postings_behind": 0})
    else:
        parts = []
        for skill in stats["top_skills"][:8]:
            parts.append(skill["skill"] + " " + str(skill["postings"]) + " (" + str(skill["share_percent"]) + "%)")
        text = ("Most requested skills, counted once per posting, from short description excerpts: "
                + ", ".join(parts) + ".")
        insights.append({"text": text, "confidence": cap(confidence(stats["skills_covered"]), "Medium"),
                         "postings_behind": stats["skills_covered"]})
    return insights