from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from langchain_core.tools import tool

from src.graph import build_graph


def iso(days_ago):
    moment = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def posting(title="Data Analyst", company="Company", days_ago=1):
    return {"id": title + company, "title": title, "company": company, "location": "Bangalore",
            "created": iso(days_ago), "salary_min": None, "salary_max": None,
            "description": "sql python", "url": ""}


def many(n):
    result = []
    for i in range(n):
        result.append(posting(company="Company " + str(i), days_ago=i % 20))
    return result


class FakeToolModel:
    def __init__(self, makes_call=True):
        self.makes_call = makes_call

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        if not self.makes_call:
            return SimpleNamespace(tool_calls=[])
        args = {"what": "data analyst", "where": "x", "country": "in", "max_days_old": 30, "page": 1}
        return SimpleNamespace(tool_calls=[{"name": "search_jobs", "args": args, "id": "1"}])


def make_tool(postings_for, error=""):
    calls = []

    @tool
    def search_jobs(what: str, where: str, country: str, max_days_old: int = 30, page: int = 1) -> dict:
        """Fake job search for tests."""
        calls.append(max_days_old)
        if error != "":
            return {"postings": [], "total_matching": 0, "source": "none", "error": error}
        return {"postings": postings_for(max_days_old), "total_matching": 99, "source": "fake", "error": ""}

    return search_jobs, calls


def make_graph(parse, tool, model=None):
    if model is None:
        model = FakeToolModel()
    return build_graph(parse, model, tool)