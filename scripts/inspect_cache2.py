import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

text = Path("cache/probe_in_data_analyst_bangalore.json").read_text(encoding="utf-8")
jobs = json.loads(text)["results"]

cutoff = datetime.now(timezone.utc) - timedelta(days=30)
recent = 0
for job in jobs:
    created = datetime.fromisoformat(job["created"].replace("Z", "+00:00"))
    if created >= cutoff:
        recent += 1
print("created in the last 30 days:", recent, "of", len(jobs))

seen = Counter()
for job in jobs:
    key = (job["title"].strip().lower(), job["company"]["display_name"].strip().lower())
    seen[key] += 1
duplicates = 0
for count in seen.values():
    if count > 1:
        duplicates = duplicates + count - 1
print("duplicates by title and company:", duplicates)

rows = []
for job in jobs:
    if job.get("salary_min"):
        rows.append((job["salary_min"], job["salary_max"], job["title"], job["company"]["display_name"]))
rows.sort()
print("lowest salaries:", rows[:4])
print("highest salaries:", rows[-3:])

analyst = 0
others = []
for job in jobs:
    if "analyst" in job["title"].lower():
        analyst = analyst + 1
    else:
        others.append(job["title"])
print("titles with 'analyst':", analyst, "of", len(jobs))
print("other titles:", others[:8])