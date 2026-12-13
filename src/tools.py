from langchain_core.tools import tool

from src.jobs_api import fetch_postings


@tool
def search_jobs(what: str, where: str, country: str, max_days_old: int = 30, page: int = 1) -> dict:
    """Search real job postings.

    what: job title to search for, for example "data analyst".
    where: city or area, or an empty string for the whole country.
    country: two-letter country code, for example "in" or "us".
    max_days_old: only postings created within this many days.
    page: result page, starting at 1. Each page holds up to 50 postings.
    Returns the postings, the total number of matching postings, and an error message if the search failed.
    """
    return fetch_postings(what, where, country, max_days_old, page)