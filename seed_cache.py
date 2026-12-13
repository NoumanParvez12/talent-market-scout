from pathlib import Path

from src.jobs_api import cache_path

params = {"country": "in", "page": 1, "what": "data analyst", "where": "bangalore",
          "results_per_page": 50, "max_days_old": 30}
source = Path("cache/probe2_in_data_analyst_bangalore_30d.json")
target = cache_path(params)
target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
print("seeded", target)