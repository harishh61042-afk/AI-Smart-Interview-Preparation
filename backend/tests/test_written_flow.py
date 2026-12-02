"""Written-answer interview through the real Flask app and database (in-memory SQLite)."""
import json

from app.extensions import db
from app.models import AnswerEvaluation, InterviewAnswer, InterviewQuestion, InterviewSession
from app.services import ai_provider, written_evaluator
from tests.helpers import answer, answer_written, start_interview

GOOD = ("I am a final year computer science student with a degree in web development. My main skills are Python, Flask and SQL, "
        "and for example I built a library management project. I am looking for a backend role where I can grow.")


def fresh(session_id):
    db.session.expire_all()
    return db.session.get(InterviewSession, session_id)


def hr(client):
    sess = start_interview(client, role="Data Analyst", itype="hr", fmt="auto", topics="")
    assert sess is not None
    return sess


def test_hr_interview_mixes_mcq_and_written_questions(logged_in):
    sess = hr(logged_in)
    kinds = [q.kind for q in sess.questions]
    assert sess.quiz_format == "mixed" and kinds.count("written") >= 4 and kinds.count("mcq") >= 4 and len(kinds) == 10
    for q in sess.questions:
        if q.is_written:
            assert q.options is None and q.expected_answer and q.key_concepts
        else:
            assert len(q.options) == 4


def test_mcq_only_format_creates_a_plain_mcq_interview(logged_in):
    sess = start_interview(logged_in, itype="hr", fmt="mcq")
    assert sess.quiz_format == "mcq" and all(q.kind == "mcq" for q in sess.questions)


def test_written_question_page_has_textarea_and_microphone_button(logged_in):
    sess = hr(logged_in)
    pos = next(q.position for q in sess.questions if q.is_written)
    html = logged_in.get(f"/interview/{sess.id}?q={pos}").get_data(as_text=True)
    assert "<textarea" in html and 'name="answer"' in html and "data-mic-btn" in html and "Speak your answer" in html
    assert 'type="radio"' not in html and "Written answer" in html
    mcq_pos = next(q.position for q in sess.questions if not q.is_written)
    mhtml = logged_in.get(f"/interview/{sess.id}?q={mcq_pos}").get_data(as_text=True)
    assert 'type="radio" name="choice"' in mhtml and "<textarea" not in mhtml and "data-mic-btn" not in mhtml


def test_submitting_a_written_answer_shows_feedback_on_three_criteria(logged_in):
    sess = hr(logged_in)
    q = next(x for x in sess.questions if x.is_written)
    resp = answer_written(logged_in, sess.id, q.position, GOOD, input_method="voice")
    assert resp.status_code == 302 and f"/feedback/{q.position}" in resp.headers["Location"]
    ans = InterviewAnswer.query.one()
    ev = ans.evaluation
    assert ans.text == GOOD and ans.input_method == "voice" and ans.selected_index is None
    assert 0 <= ev.score <= 10 and ev.relevance is not None and ev.completeness is not None and ev.communication is not None
    assert ans.is_correct == (ev.score >= 6) and ev.mode == "local"
    html = logged_in.get(f"/interview/{sess.id}/feedback/{q.position}").get_data(as_text=True)
    for word in ("Relevance", "Completeness", "Communication", "Your answer", "Approximate local evaluation", "Strengths", "How to improve"):
        assert word in html, word


def test_empty_blank_and_oversized_written_answers_are_rejected(logged_in):
    sess = hr(logged_in)
    pos = next(q.position for q in sess.questions if q.is_written)
    for text in ("", "   \n  ", None):
        answer_written(logged_in, sess.id, pos, text or "")
    assert InterviewAnswer.query.count() == 0
    resp = answer_written(logged_in, sess.id, pos, "word " * 1000)
    assert InterviewAnswer.query.count() == 0 and resp.status_code == 302


def test_html_in_an_answer_is_escaped_and_a_forged_score_is_ignored(logged_in):
    sess = hr(logged_in)
    pos = next(q.position for q in sess.questions if q.is_written)
    answer_written(logged_in, sess.id, pos, "<script>alert(1)</script> idk", score="10", is_correct="1", relevance="10")
    html = logged_in.get(f"/interview/{sess.id}/feedback/{pos}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html
    assert InterviewAnswer.query.one().evaluation.score < 5


def test_a_written_question_cannot_be_answered_twice(logged_in):
    sess = hr(logged_in)
    pos = next(q.position for q in sess.questions if q.is_written)
    answer_written(logged_in, sess.id, pos, GOOD)
    answer_written(logged_in, sess.id, pos, "different answer now")
    assert InterviewAnswer.query.count() == 1 and InterviewAnswer.query.one().text == GOOD


def test_choice_posted_to_a_written_question_is_not_accepted(logged_in):
    sess = hr(logged_in)
    pos = next(q.position for q in sess.questions if q.is_written)
    answer(logged_in, sess.id, pos, 0)
    assert InterviewAnswer.query.count() == 0


def test_full_mixed_interview_report_and_review(logged_in):
    sess = hr(logged_in)
    for q in sess.questions:
        if q.is_written:
            answer_written(logged_in, sess.id, q.position, GOOD)
        else:
            answer(logged_in, sess.id, q.position, q.correct_index)
    html = logged_in.get(f"/interview/{sess.id}/report", follow_redirects=True).get_data(as_text=True)
    sess = fresh(sess.id)
    assert sess.status == "completed" and sess.report["written"]["answered"] == sess.report["written"]["total"] >= 4
    assert sess.correct_count + sess.incorrect_count == 10 and 50 <= sess.score_pct <= 100
    assert "Written-answer feedback" in html and "Communication" in html and "Relevance" in html
    review = logged_in.get(f"/interview/{sess.id}/review").get_data(as_text=True)
    assert review.count("Written answer") >= 4 and "Guide to a good answer" in review and "Your answer · Correct" in review
    assert logged_in.get("/career/").status_code == 200 and logged_in.get("/dashboard").status_code == 200 and logged_in.get("/history").status_code == 200


def test_another_user_cannot_answer_a_written_question(logged_in, second_client):
    from tests.helpers import register
    sess = hr(logged_in)
    pos = next(q.position for q in sess.questions if q.is_written)
    register(second_client, name="Other", email="other@example.com")
    assert answer_written(second_client, sess.id, pos, GOOD).status_code == 404
    assert InterviewAnswer.query.count() == 0


def test_ai_feedback_is_used_for_written_answers_and_falls_back_on_error(logged_in, app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    logged_in.post("/profile/ai", data={"provider": "openai"})
    ok = {"relevance": 9, "completeness": 8, "communication": 7, "strengths": ["Well organised"], "weaknesses": ["Could be longer"],
          "suggestions": ["Add a result"], "sample_answer": "Model answer."}
    replies = iter([json.dumps(ok), "garbage"])
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: next(replies))
    sess = start_interview(logged_in, itype="hr", fmt="written", topics="")
    assert all(q.is_written for q in sess.questions)
    answer_written(logged_in, sess.id, 1, GOOD)
    ev = fresh(sess.id).questions[0].answer.evaluation
    assert ev.mode == "openai" and (ev.relevance, ev.completeness, ev.communication) == (9, 8, 7) and ev.score == written_evaluator.overall(9, 8, 7)
    resp = answer_written(logged_in, sess.id, 2, GOOD)                       # second call: unusable AI reply
    assert fresh(sess.id).questions[1].answer.evaluation.mode == "local"
    page = logged_in.get(resp.headers["Location"])
    assert page.status_code == 200 and b"test-key" not in page.data


def test_existing_mcq_questions_keep_working_with_the_new_columns(logged_in):
    sess = start_interview(logged_in, fmt="mcq")
    q = sess.questions[0]
    answer(logged_in, sess.id, 1, q.correct_index)
    assert InterviewAnswer.query.one().is_correct is True and q.kind == "mcq"
