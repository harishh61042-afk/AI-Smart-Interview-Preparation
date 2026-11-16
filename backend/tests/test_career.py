"""Career & learning recommendations."""
import re

import pytest

from app.career.routes import sync_recommendations
from app.models import CareerRecommendation, User
from app.services.career_recommender import PRIORITY_ORDER, build_recommendations, build_roadmap
from app.services.resources import CERTIFICATIONS, RESOURCES
from tests.helpers import evaluate, full_analysis, register, upload_resume


def _profile(**over):
    base = {"role": "Python Developer", "goals": "", "resume_skills": ["Python", "Flask"],
            "missing": [{"skill": "SQL", "priority": "High", "learning_topic": "SQL fundamentals", "practice_idea": "Build a library DB",
                         "reason": "Required", "related_to": None}],
            "related": [], "ats": {"overall": 45.0, "missing_sections": ["Projects"]}, "interview": None}
    base.update(over)
    return base


def test_missing_skill_gets_learning_practice_and_project_recommendations():
    keys = {r["source_key"] for r in build_recommendations(_profile())}
    assert {"skill:sql", "practice:sql", "project:gap"} <= keys


def test_recommendations_depend_on_the_users_results():
    a = {r["source_key"] for r in build_recommendations(_profile())}
    b = {r["source_key"] for r in build_recommendations(_profile(missing=[], ats={"overall": 90, "missing_sections": []}))}
    assert a != b and "skill:sql" not in b


def test_interview_weaknesses_create_revision_items():
    prof = _profile(interview={"sessions": 2, "avg": 4.5, "weak_topics": [{"topic": "SQL", "avg": 3.0, "missing": ["joins"]}]})
    recs = {r["source_key"]: r for r in build_recommendations(prof)}
    assert recs["interview:sql"]["priority"] == "High" and "joins" in recs["interview:sql"]["detail"]


def test_career_goals_add_skills():
    keys = {r["source_key"] for r in build_recommendations(_profile(goals="I want to learn Docker", missing=[]))}
    assert "goal:docker" in keys


def test_recommendation_shape_and_unique_keys():
    recs = build_recommendations(_profile())
    assert len({r["source_key"] for r in recs}) == len(recs)
    for r in recs:
        assert r["priority"] in PRIORITY_ORDER and r["title"] and r["reason"]
        assert r["category"] in ("skill", "practice", "project", "certification", "interview", "next_step")


def test_roadmap_has_five_steps():
    roadmap = build_roadmap([{"category": r["category"], "obj": r} for r in build_recommendations(_profile())])
    assert [s["step"] for s in roadmap] == [1, 2, 3, 4, 5] and roadmap[0]["items"]


def test_resource_catalogue_only_has_https_urls():
    urls = [v[1] for v in RESOURCES.values()] + [v[1] for v in CERTIFICATIONS.values()]
    assert urls and all(re.match(r"^https://[a-z0-9.\-]+\.[a-z]{2,}/?\S*$", u) for u in urls)


def test_no_guarantees_are_promised():
    text = " ".join((r["detail"] or "") + r["reason"] for r in build_recommendations(_profile())).lower()
    assert "guarantee" not in text and "will get the job" not in text


def test_refresh_keeps_completed_items_as_history(app):
    user = User(name="T", email="t@example.com")
    user.set_password("Passw0rd123")
    from app.extensions import db
    db.session.add(user)
    db.session.commit()
    sync_recommendations(user, build_recommendations(_profile()))
    done = CareerRecommendation.query.filter_by(user_id=user.id, source_key="skill:sql").one()
    done.is_completed = True
    db.session.commit()
    sync_recommendations(user, build_recommendations(_profile(missing=[])))  # SQL no longer a gap
    row = CareerRecommendation.query.filter_by(user_id=user.id, source_key="skill:sql").one()
    assert row.is_completed is True and row.is_active is False


def test_career_page_explains_what_is_missing_first(logged_in):
    resp = logged_in.get("/career/")
    assert resp.status_code == 200 and b"Complete these first" in resp.data


def test_career_page_toggle_and_refresh(logged_in):
    full_analysis(logged_in)
    page = logged_in.get("/career/")
    assert page.status_code == 200 and b"Learn" in page.data
    rec = CareerRecommendation.query.filter_by(is_active=True).first()
    logged_in.post(f"/career/{rec.id}/toggle")
    assert CareerRecommendation.query.get(rec.id).is_completed is True
    logged_in.post("/career/refresh")
    assert CareerRecommendation.query.get(rec.id).is_completed is True
