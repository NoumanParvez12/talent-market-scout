import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

params = {
    "app_id": os.environ["ADZUNA_APP_ID"],
    "app_key": os.environ["ADZUNA_APP_KEY"],
    "what": "data analyst",
    "where": "bangalore",
    "results_per_page": 50,
    "max_days_old": 30,
}
url = "https://api.adzuna.com/v1/api/jobs/in/search/1"
response = requests.get(url, params=params, timeout=20)
print("status:", response.status_code)
if response.status_code != 200:
    print(response.text[:300])
    raise SystemExit

data = response.json()
Path("cache").mkdir(exist_ok=True)
Path("cache/probe2_in_data_analyst_bangalore_30d.json").write_text(json.dumps(data), encoding="utf-8")

jobs = data.get("results", [])
print("total matching now:", data.get("count"), "| returned:", len(jobs))
cutoff = datetime.now(timezone.utc) - timedelta(days=30)
recent = 0
for job in jobs:
    created = datetime.fromisoformat(job["created"].replace("Z", "+00:00"))
    if created >= cutoff:
        recent = recent + 1
print("created in the last 30 days:", recent, "of", len(jobs))
dates = sorted(job["created"] for job in jobs)
print("oldest and newest:", dates[0], dates[-1])
with_salary = 0
for job in jobs:
    if job.get("salary_min"):
        with_salary = with_salary + 1
print("with salary:", with_salary, "of", len(jobs))