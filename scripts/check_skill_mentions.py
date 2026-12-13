import json
import re

from src.jobs_api import cache_path

params = {"country": "in", "page": 1, "what": "data analyst", "where": "bangalore",
          "results_per_page": 50, "max_days_old": 30}
data = json.loads(cache_path(params).read_text(encoding="utf-8"))
postings = data["results"]
for word in ["sql", "power bi", "python", "excel", "tableau"]:
    pattern = re.compile(r"\b" + re.escape(word) + r"\b", re.IGNORECASE)
    count = 0
    for posting in postings:
        if pattern.search(posting["description"]):
            count = count + 1
    print(word, count, "of", len(postings))