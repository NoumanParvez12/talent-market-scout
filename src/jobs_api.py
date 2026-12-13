import hashlib
import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

CACHE_DIR = Path("cache")
SUPPORTED = ["in", "us", "gb", "au", "ca", "de", "fr", "nl", "pl", "br", "za"]
PAUSE_SECONDS = 13  # the plan allows 5 calls a minute

BUDGET = {"max_live_calls": 4, "live_calls": 0}


def reset_budget(max_live_calls=4):
    BUDGET["max_live_calls"] = max_live_calls
    BUDGET["live_calls"] = 0


def cache_path(params):
    text = json.dumps(params, sort_keys=True)
    key = hashlib.sha256(text.encode()).hexdigest()[:16]
    return CACHE_DIR / ("adzuna_" + key + ".json")


def to_posting(raw):
    company = raw.get("company") or {}
    location = raw.get("location") or {}
    return {
        "id": str(raw.get("id", "")),
        "title": raw.get("title", ""),
        "company": company.get("display_name", ""),
        "location": location.get("display_name", ""),
        "created": raw.get("created", ""),
        "salary_min": raw.get("salary_min"),
        "salary_max": raw.get("salary_max"),
        "description": raw.get("description", ""),
        "url": raw.get("redirect_url", ""),
        "salary_is_predicted": str(raw.get("salary_is_predicted", "0")),
    }


def failure(message):
    return {"postings": [], "total_matching": 0, "source": "none", "error": message}


def fetch_postings(what, where, country, max_days_old=30, page=1):
    country = country.strip().lower()
    if country not in SUPPORTED:
        return failure("Unsupported country: " + country)

    params = {
        "country": country,
        "page": page,
        "what": what.strip().lower(),
        "where": where.strip().lower(),
        "results_per_page": 50,
        "max_days_old": max_days_old,
    }
    path = cache_path(params)

    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        source = "cache"
    else:
        if BUDGET["live_calls"] >= BUDGET["max_live_calls"]:
            return failure("Live call limit for this run reached")
        app_id = os.environ.get("ADZUNA_APP_ID")
        app_key = os.environ.get("ADZUNA_APP_KEY")
        if not app_id or not app_key:
            return failure("Adzuna keys are missing from .env")

        if BUDGET["live_calls"] > 0:
            time.sleep(PAUSE_SECONDS)
        BUDGET["live_calls"] = BUDGET["live_calls"] + 1

        query = {
            "app_id": app_id,
            "app_key": app_key,
            "what": params["what"],
            "results_per_page": 50,
            "max_days_old": max_days_old,
        }
        if params["where"] != "":
            query["where"] = params["where"]
        url = "https://api.adzuna.com/v1/api/jobs/" + country + "/search/" + str(page)
        try:
            response = requests.get(url, params=query, timeout=20)
        except requests.RequestException as error:
            return failure("Adzuna request failed: " + type(error).__name__)
        if response.status_code != 200:
            return failure("Adzuna returned status " + str(response.status_code))

        data = response.json()
        CACHE_DIR.mkdir(exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        source = "live"

    postings = []
    for raw in data.get("results", []):
        postings.append(to_posting(raw))
    return {"postings": postings, "total_matching": data.get("count", 0), "source": source, "error": ""}