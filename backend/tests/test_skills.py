"""Skill dictionary and skill-gap calculation (pure functions)."""
import pytest

from app.services.skill_analyzer import (analyze_skill_gap, extract_skills, flat_skills, job_skill_priorities,
                                         with_soft_skills)


def test_aliases_map_to_one_normalised_name():
    assert flat_skills(extract_skills("I use JS and JavaScript daily")).count("JavaScript") == 1


def test_similar_names_are_not_confused():
    assert "Java" not in flat_skills(extract_skills("Strong JavaScript skills"))
    assert "SQL" not in flat_skills(extract_skills("Worked with MySQL"))
    assert "MySQL" in flat_skills(extract_skills("Worked with MySQL"))
    assert "Java" in flat_skills(extract_skills("Java and JavaScript"))


def test_skills_are_grouped_into_categories():
    grouped = extract_skills("Python, MySQL, Docker, Flask, Machine Learning, Git, teamwork")
    assert "Python" in grouped["Programming Languages"]
    assert "MySQL" in grouped["Databases"]
    assert "Docker" in grouped["Cloud & DevOps"]
    assert "Flask" in grouped["Frameworks & Libraries"]
    assert "Machine Learning" in grouped["Data Science & AI"]
    assert "Teamwork" in grouped["Communication & Soft Skills"]


def test_coverage_and_gap_formula():
    gap = analyze_skill_gap(extract_skills("Python"), "We need Python, SQL and Docker.", "Developer")
    assert gap["required_count"] == 3 and gap["matched_count"] == 1
    assert gap["coverage_pct"] == pytest.approx(33.3, abs=0.1)
    assert gap["gap_pct"] == pytest.approx(66.7, abs=0.1)
    assert gap["coverage_pct"] + gap["gap_pct"] == pytest.approx(100.0, abs=0.1)
    assert set(gap["matched"]) == {"Python"} and set(gap["missing"]) == {"SQL", "Docker"}


def test_no_division_by_zero_when_no_skills_in_job_description():
    gap = analyze_skill_gap(extract_skills("Python"), "A friendly company that likes people.", "Anything")
    assert gap["coverage_pct"] is None and gap["gap_pct"] is None
    assert gap["message"] and gap["items"] == []


def test_every_missing_skill_has_guidance_and_priority():
    gap = analyze_skill_gap(extract_skills("Python"), "Required: Python, Docker and AWS. Docker is essential.", "DevOps")
    missing = [i for i in gap["items"] if i["status"] == "missing"]
    assert {i["skill"] for i in missing} == {"Docker", "AWS"}
    for item in missing:
        assert item["priority"] in ("High", "Medium", "Low")
        assert item["reason"] and item["learning_topic"] and item["practice_idea"]


def test_required_skills_get_higher_priority_than_optional_ones():
    prio = job_skill_priorities("Must have strong Docker experience.\nNice to have: Kubernetes.")
    assert prio["Docker"]["score"] > prio["Kubernetes"]["score"]
    assert prio["Docker"]["priority"] == "High" and prio["Kubernetes"]["priority"] == "Low"


def test_related_skill_is_partial_not_matched():
    gap = analyze_skill_gap(extract_skills("MySQL and Flask"), "We use PostgreSQL and Django.", "Backend")
    statuses = {i["skill"]: i for i in gap["items"]}
    assert statuses["PostgreSQL"]["status"] == "related" and "MySQL" in statuses["PostgreSQL"]["related_to"]
    assert statuses["Django"]["status"] == "related"
    assert gap["matched_count"] == 0 and gap["coverage_pct"] == 0.0


def test_mysql_implies_sql():
    gap = analyze_skill_gap(extract_skills("MySQL"), "SQL knowledge is required.", "Analyst")
    assert gap["matched"] == ["SQL"]


def test_soft_skills_count_when_included():
    grouped = with_soft_skills(extract_skills("Python"), ["Teamwork", "Communication"])
    gap = analyze_skill_gap(grouped, "Python required. Good communication and teamwork.", "Dev")
    assert gap["coverage_pct"] == 100.0 and gap["missing"] == []


def test_skill_gap_without_jd_uses_inferred_or_target_role():
    gap = analyze_skill_gap(extract_skills("Python, Flask, SQL"), "", "")
    assert gap["required_count"] > 0 and gap["coverage_pct"] is not None
    assert "Python" in gap["matched"]
    gap_empty = analyze_skill_gap({}, "", "")
    assert gap_empty["coverage_pct"] is None and gap_empty["message"] and gap_empty["items"] == []
