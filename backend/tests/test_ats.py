"""ATS scoring (pure functions: no database needed)."""
import pytest

from app.services.ats_scorer import (DEFAULT_WEIGHTS, keyword_coverage, score_label, score_resume, tfidf_cosine)
from tests.sample_data import JD_TEXT, RESUME_TEXT, UNRELATED_RESUME_TEXT, analysis_for


def _score(text=RESUME_TEXT, jd=JD_TEXT, weights=None):
    return score_resume(text, analysis_for(text), jd, weights)


def test_scores_are_between_0_and_100():
    result = _score()
    assert 0 <= result["overall"] <= 100
    assert set(result["categories"]) == set(DEFAULT_WEIGHTS)
    assert all(0 <= v <= 100 for v in result["categories"].values())


def test_default_weights_sum_to_one():
    assert sum(DEFAULT_WEIGHTS.values()) == pytest.approx(1.0)


def test_overall_is_weighted_sum_of_categories():
    result = _score()
    expected = sum(result["categories"][k] * DEFAULT_WEIGHTS[k] for k in DEFAULT_WEIGHTS)
    assert result["overall"] == pytest.approx(expected, abs=0.2)


def test_score_is_deterministic_not_random():
    assert _score()["overall"] == _score()["overall"]


def test_relevant_resume_scores_higher_than_unrelated_resume():
    assert _score()["overall"] > _score(UNRELATED_RESUME_TEXT)["overall"] + 10


def test_weights_are_configurable():
    only_keywords = {"keyword_coverage": 1.0, "section_completeness": 0.0, "formatting": 0.0, "skills_experience": 0.0}
    result = _score(weights=only_keywords)
    assert result["overall"] == pytest.approx(result["categories"]["keyword_coverage"], abs=0.1)


def test_keyword_coverage_finds_real_matches_and_missing_keywords():
    kw = keyword_coverage(RESUME_TEXT, JD_TEXT)
    assert "Python" in kw["matched"] and "Flask" in kw["matched"]
    assert "Docker" in kw["missing"] and "AWS" in kw["missing"]
    assert 0 <= kw["coverage"] <= 100
    assert set(kw["matched"]).isdisjoint(kw["missing"])


def test_tfidf_cosine_similarity_bounds():
    assert tfidf_cosine("python flask sql developer", "python flask sql developer") > 0.99
    assert tfidf_cosine("python flask sql", "cooking baking kitchen") == pytest.approx(0.0, abs=0.01)


def test_empty_job_description_does_not_crash():
    result = _score(jd="")
    assert 0 <= result["overall"] <= 100
    assert any("keyword" in line.lower() for line in result["explanation"])
    assert any("resume-only" in line.lower() for line in result["explanation"])


def test_resume_only_score_reflects_resume_strength():
    strong = _score(RESUME_TEXT, jd="")
    empty = _score("Just a short note with no skills or structure.", jd="")
    assert strong["overall"] > empty["overall"] + 20
    assert strong["matched_keywords"]
    assert strong["cosine"] == 0.0


def test_explanation_never_claims_to_be_an_official_ats():
    text = " ".join(_score()["explanation"]).lower()
    assert "estimate" in text and "does not represent" in text


@pytest.mark.parametrize("score,label", [(90, "Strong match"), (75, "Strong match"), (60, "Moderate match"), (20, "Needs work")])
def test_score_labels(score, label):
    assert score_label(score) == label
