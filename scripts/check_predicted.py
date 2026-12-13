import json
from collections import Counter
from pathlib import Path

for path in sorted(Path("cache").glob("adzuna_*.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    jobs = data.get("results", [])
    flags = Counter()
    with_salary = 0
    software = 0
    for job in jobs:
        if job.get("title") and "software" in job["title"].lower():
            software += 1
        if job.get("salary_min"):
            with_salary += 1
            flags[str(job.get("salary_is_predicted"))] += 1
    print(path.name, "| jobs:", len(jobs), "| with salary:", with_salary,
          "| predicted flag (0 = posted, 1 = estimated):", dict(flags), "| 'software' in title:", software)