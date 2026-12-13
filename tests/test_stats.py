from helpers import posting

from src.skills import count_skills
from src.stats import confidence, pay_summary, pay_values


def with_pay(low, high):
    item = posting()
    item["salary_min"] = low
    item["salary_max"] = high
    return item


def test_pay_skips_wide_ranges_and_values_below_the_floor():
    postings = [with_pay(300000, 500000), with_pay(600000, 800000), with_pay(100000, 100000),
                with_pay(100000, 1500000), posting()]
    values, with_salary, skipped, estimated = pay_values(postings, "in")
    assert estimated == 0
    assert values == [400000, 700000]
    assert with_salary == 4
    assert skipped == 2
    assert pay_summary(values)["median"] == 550000


def test_skills_are_merged_and_counted_once_per_posting():
    counts = count_skills([["Postgres", "SQL"], ["PostgreSQL", "sql", "SQL"], ["Excel"]])
    assert counts["postgresql"] == 2
    assert counts["sql"] == 2
    assert counts["excel"] == 1


def test_confidence_thresholds():
    assert confidence(30) == "High"
    assert confidence(29) == "Medium"
    assert confidence(10) == "Medium"
    assert confidence(9) == "Low"

def test_estimated_salaries_are_not_counted_as_disclosed():
    estimated_posting = with_pay(500000, 700000)
    estimated_posting["salary_is_predicted"] = "1"
    values, with_salary, skipped, estimated = pay_values([estimated_posting, with_pay(500000, 700000)], "in")
    assert values == [600000]
    assert with_salary == 1
    assert estimated == 1