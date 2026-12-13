import json
import os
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
}
url = "https://api.adzuna.com/v1/api/jobs/in/search/1"
response = requests.get(url, params=params, timeout=20)
print("status:", response.status_code)
if response.status_code != 200:
    print(response.text[:300])
    raise SystemExit

data = response.json()
Path("cache").mkdir(exist_ok=True)
Path("cache/probe_in_data_analyst_bangalore.json").write_text(json.dumps(data), encoding="utf-8")

results = data.get("results", [])
print("total matching:", data.get("count"))
print("returned:", len(results))
if results:
    print("fields:", sorted(results[0].keys()))
for job in results[:5]:
    company = job.get("company", {}).get("display_name")
    print(job.get("title"), "|", company, "|", job.get("salary_min"), job.get("salary_max"), job.get("salary_is_predicted"))
with_salary = [job for job in results if job.get("salary_min")]
print("with salary:", len(with_salary), "of", len(results))