import json
import statistics
from collections import Counter
from pathlib import Path

text = Path("cache/probe_in_data_analyst_bangalore.json").read_text(encoding="utf-8")
jobs = json.loads(text)["results"]
print("jobs:", len(jobs))

predicted = Counter()
for job in jobs:
    predicted[str(job.get("salary_is_predicted"))] += 1
print("salary_is_predicted values:", dict(predicted))

with_salary = []
stated = []
for job in jobs:
    if job.get("salary_min"):
        with_salary.append(job)
        if str(job.get("salary_is_predicted")) == "0":
            stated.append(job)
print("with salary:", len(with_salary), "| not predicted:", len(stated))

mins = sorted(job["salary_min"] for job in with_salary)
print("salary_min smallest and largest:", mins[0], mins[-1])

lengths = []
for job in jobs:
    lengths.append(len(job.get("description", "")))
print("description length min, median, max:", min(lengths), statistics.median(lengths), max(lengths))

dates = sorted(job["created"] for job in jobs)
print("created from", dates[0], "to", dates[-1])
print("contract_time:", dict(Counter(job.get("contract_time") for job in jobs)))

names = Counter(job["location"]["display_name"] for job in jobs)
print("locations:", names.most_common(5))
print("sample description:", jobs[0]["description"][:300])