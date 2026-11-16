"""Database relationships, cascades and per-user data isolation."""
from app.extensions import db
from app.models import (ATSEvaluation, AnswerEvaluation, InterviewAnswer, InterviewQuestion, InterviewSession, Resume,
                        ResumeSuggestion, SkillGapAnalysis, SkillGapItem, User)
from tests.helpers import evaluate, full_analysis, login, logout, register, start_interview, upload_resume


def test_relationships_and_user_delete_cascade(logged_in):
    full_analysis(logged_in)
    sess = start_interview(logged_in)
    q = sess.questions[0]
    ans = InterviewAnswer(question_id=q.id, text=q.options[0], selected_index=0, is_correct=(q.correct_index == 0))
    ans.evaluation = AnswerEvaluation(score=5.0, mode="mcq")
    db.session.add(ans)
    db.session.commit()

    user = User.query.one()
    resume = user.resumes.first()
    ev = user.evaluations.first()
    assert resume.analysis.resume_id == resume.id
    assert ev.skill_gap.items and ev.suggestions and ev.user is user
    assert q.answer.evaluation.score == 5.0 and sess.user is user

    db.session.delete(user)
    db.session.commit()
    for model in (Resume, ATSEvaluation, SkillGapAnalysis, SkillGapItem, ResumeSuggestion, InterviewSession, InterviewQuestion,
                  InterviewAnswer, AnswerEvaluation):
        assert model.query.count() == 0, model.__name__


def test_users_cannot_see_each_others_records(client, second_client):
    register(client, email="a@example.com")
    rid, ev = full_analysis(client)
    sess = start_interview(client)
    gap_id = ev.skill_gap.id
    register(second_client, name="Other", email="b@example.com")

    for url in (f"/resume/{rid}", f"/ats/{ev.id}", f"/ats/{ev.id}/suggestions", f"/ats/{ev.id}/download", f"/skills/{gap_id}",
                f"/interview/{sess.id}", f"/interview/{sess.id}/report", f"/interview/{sess.id}/feedback/1", f"/interview/{sess.id}/review"):
        assert second_client.get(url).status_code == 404, url
    assert second_client.post(f"/resume/{rid}/delete").status_code == 404
    assert second_client.post(f"/resume/{rid}/evaluate", data={"job_title": "x" * 3, "job_description": "y" * 60}).status_code == 404
    assert second_client.post(f"/interview/{sess.id}/answer/1", data={"choice": "0"}).status_code == 404
    assert second_client.post(f"/interview/{sess.id}/delete").status_code == 404
    assert Resume.query.get(rid).deleted_at is None and InterviewSession.query.get(sess.id) is not None


def test_history_only_lists_own_records(client, second_client):
    register(client, email="a@example.com")
    full_analysis(client)
    register(second_client, name="Other", email="b@example.com")
    page = second_client.get("/history")
    assert page.status_code == 200 and b"Python Developer" not in page.data


def test_other_users_cannot_toggle_recommendations(client, second_client):
    register(client, email="a@example.com")
    full_analysis(client)
    client.get("/career/")
    from app.models import CareerRecommendation
    rec = CareerRecommendation.query.first()
    register(second_client, name="Other", email="b@example.com")
    assert second_client.post(f"/career/{rec.id}/toggle").status_code == 404
    assert CareerRecommendation.query.get(rec.id).is_completed is False
