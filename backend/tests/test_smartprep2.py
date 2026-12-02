"""Tests for the opt-in SmartPrep 2 additions that work without external credentials."""
from app.models import PreparationPlan, PreparationTask
from tests.helpers import full_analysis


def test_plan_requires_real_results_and_shows_setup_form(logged_in):
    response = logged_in.get("/career/plan")
    assert response.status_code == 200
    assert b"Generate preparation plan" in response.data
    no_results = logged_in.post("/career/plan", data={
        "target_role": "Data Analyst", "duration_days": "7", "daily_minutes": "60", "difficulty": "beginner"
    })
    assert no_results.status_code == 302
    assert PreparationPlan.query.count() == 0


def test_plan_uses_saved_assessment_and_preserves_completion_on_reschedule(logged_in):
    full_analysis(logged_in)
    response = logged_in.post("/career/plan", data={
        "target_role": "Software Engineer", "duration_days": "7", "target_date": "",
        "daily_minutes": "60", "difficulty": "intermediate"
    })
    assert response.status_code == 302
    plan = PreparationPlan.query.one()
    task = PreparationTask.query.filter_by(plan_id=plan.id).first()
    assert plan.method_version == "planner-v1" and task is not None
    assert logged_in.get(f"/career/plan?plan_id={plan.id}").status_code == 200
    logged_in.post(f"/career/plan/{plan.id}/task/{task.id}/toggle")
    assert task.is_completed is True
    moved = logged_in.post(f"/career/plan/{plan.id}/task/{task.id}/reschedule", data={"day": "7"})
    assert moved.status_code == 302
    assert task.is_completed is True and task.day_number == 7


def test_preparation_plan_is_private_to_owner(logged_in, second_client):
    full_analysis(logged_in)
    logged_in.post("/career/plan", data={
        "target_role": "Software Engineer", "duration_days": "7", "target_date": "",
        "daily_minutes": "60", "difficulty": "beginner"
    })
    plan = PreparationPlan.query.one()
    from tests.helpers import register
    register(second_client, name="Other", email="other-plan@example.com")
    assert second_client.get(f"/career/plan?plan_id={plan.id}").status_code == 200
    task = PreparationTask.query.filter_by(plan_id=plan.id).first()
    assert second_client.post(f"/career/plan/{plan.id}/task/{task.id}/toggle").status_code == 404
