from app.analysis.postings import dedupe, is_title_relevant
from app.analysis.salary import compute_salary_stats, detect_period
from app.analysis.skills import canonical_skill, merge_skill_counts
from app.analysis.stats import confidence_for, uses_only_known_numbers


def test_skill_variants_merge_and_count_once_per_posting():
    counts = dict(merge_skill_counts([["Postgres", "PostgreSQL", "SQL"], ["postgre sql"], ["JS", "javascript"]]))
    assert counts["PostgreSQL"] == 2
    assert counts["JavaScript"] == 1
    assert canonical_skill("Power BI skills")[1] == "Power BI"


def test_salary_period_detection():
    assert detect_period(45, "USD") == ("hour", "magnitude")
    assert detect_period(95_000, "USD") == ("year", "magnitude")
    assert detect_period(5_000, "USD") == ("month", "magnitude")
    assert detect_period(450, "GBP") == ("day", "magnitude")
    assert detect_period(1_200_000, "INR") == ("year", "magnitude")
    # text cue wins when plausible, loses when it contradicts the magnitude
    assert detect_period(4_000, "USD", "paid per month") == ("month", "text")
    assert detect_period(90_000, "USD", "$45 per hour") == ("year", "magnitude")


def test_salary_stats_exclude_predicted_and_annualise_hourly():
    posts = [
        {"id": "a", "salary_min": 50, "salary_max": 50, "currency": "USD"},          # hourly -> 104k
        {"id": "b", "salary_min": 90_000, "salary_max": 110_000, "currency": "USD"},  # 100k
        {"id": "c", "salary_min": 80_000, "salary_max": None, "currency": "USD"},     # 80k
        {"id": "d", "salary_min": 70_000, "salary_max": 70_000, "currency": "USD", "salary_is_predicted": True},
        {"id": "e", "currency": "USD"},
        {"id": "f", "salary_min": 3, "salary_max": 3, "currency": "USD"},            # implausible
    ]
    st = compute_salary_stats(posts, "USD")
    assert st.n_disclosed == 3 and st.n_predicted_excluded == 1 and st.n_inconsistent_excluded == 1
    assert st.median == 100_000
    assert st.n_annualised_from_other_period == 1
    assert round(st.disclosure_share, 2) == 0.5


def test_dedupe_by_id_and_fingerprint():
    a = {"id": "1", "title": "Data Analyst", "company": "Acme", "location": "Pune, India"}
    b = {"id": "2", "title": "Data  analyst", "company": "ACME", "location": "Pune"}
    c = {"id": "1", "title": "Other", "company": "X", "location": "Y"}
    merged, added = dedupe([], [a, b, c])
    assert added == 1 and len(merged) == 1


def test_title_relevance_prefilter():
    v = ["data analyst", "business intelligence analyst"]
    assert is_title_relevant("Senior Data Analyst", v)
    assert is_title_relevant("BI Analyst - Business Intelligence", v)
    assert not is_title_relevant("Business Analyst", v)
    assert is_title_relevant("Civil Engineering Lead", ["civil engineer"])


def test_confidence_thresholds():
    assert confidence_for(40, 100) == "High"
    assert confidence_for(15, 100) == "Medium"
    assert confidence_for(5, 100) == "Low"
    assert confidence_for(40, 15) == "Medium"            # small overall sample caps at Medium
    assert confidence_for(40, 100, dispersion=0.9) == "Medium"


def test_number_guard():
    assert uses_only_known_numbers("12 of 40 postings (30%)", {12, 40, 30})
    assert not uses_only_known_numbers("about 55% of postings", {12, 40, 30})
