"""Multiple-choice mock interview through the real Flask app and database (tests use in-memory SQLite, never your MySQL)."""
import json

import pytest

from app.extensions import db
from app.models import AnswerEvaluation, InterviewAnswer, InterviewQuestion, InterviewSession, User, utcnow
from app.services import ai_provider
from app.services.interview_generator import generate_questions
from tests.helpers import answer, answer_all, evaluate, login, logout, register, start_interview, upload_resume


def fresh(session_id):
    db.session.expire_all()
    return db.session.get(InterviewSession, session_id)


def finish(client, session_id):
    return client.post(f"/interview/{session_id}/finish", follow_redirects=True)


# --------------------------------------------------------------------------------- starting
def test_new_interview_has_ten_questions_with_four_options_each(logged_in):
    sess = start_interview(logged_in, n=10)
    assert sess is not None and sess.quiz_format == "mcq" and sess.status == "in_progress"
    assert len(sess.questions) == 10 and sess.num_questions == 10 and sess.created_at is not None
    assert [q.position for q in sess.questions] == list(range(1, 11))
    for q in sess.questions:
        assert len(q.options) == 4 and len(set(q.options)) == 4
        assert q.correct_index in (0, 1, 2, 3) and q.explanation and q.topic and q.difficulty
    assert len({q.text for q in sess.questions}) == 10           # no repeats inside one interview


def test_interview_cannot_start_with_fewer_than_ten_questions(logged_in):
    for n in (1, 3, 9, 0, 21):
        assert start_interview(logged_in, n=n) is None, n
    assert InterviewSession.query.count() == 0
    resp = logged_in.post("/interview/", data={"job_role": "Python Developer", "interview_type": "technical", "difficulty": "beginner",
                                               "num_questions": 5, "topics": "", "resume_id": 0})
    assert b"at least 10" in resp.data and InterviewSession.query.count() == 0


def test_default_length_is_ten_and_form_enforces_minimum(logged_in):
    page = logged_in.get("/interview/")
    assert page.status_code == 200 and b'value="10"' in page.data and b'min="10"' in page.data
    assert b"type your answers" not in page.data


def test_data_analyst_interview_is_about_data_skills(logged_in):
    sess = start_interview(logged_in, role="Data Analyst", topics="")
    topics = {q.topic for q in sess.questions}
    assert {"SQL", "Excel", "Statistics", "Data Cleaning", "Data Visualization"} <= topics
    assert not topics & {"Java", "React", "Linux"}


# --------------------------------------------------------------------------------- the question page
def test_question_page_has_four_radio_options_and_hides_the_answer(logged_in):
    sess = start_interview(logged_in)
    page = logged_in.get(f"/interview/{sess.id}")
    html = page.get_data(as_text=True)
    assert page.status_code == 200
    assert html.count('type="radio" name="choice"') == 4 and "Submit answer" in html
    assert "<textarea" not in html                                   # the old typed-answer box is gone
    assert "Question <b>1</b> of 10" in html and "progressbar" in html
    for hidden in ("is-correct", "t-correct", "Why this is the answer"):
        assert hidden not in html                                    # nothing reveals the right option before answering


# --------------------------------------------------------------------------------- submitting
def test_empty_or_invalid_choices_are_rejected(logged_in):
    sess = start_interview(logged_in)
    resp = logged_in.post(f"/interview/{sess.id}/answer/1", data={}, follow_redirects=True)
    assert b"select exactly one answer" in resp.data
    for bad in ("", "4", "-1", "a", "B", "1 2", "9999", "0;1"):
        logged_in.post(f"/interview/{sess.id}/answer/1", data={"choice": bad})
    logged_in.post(f"/interview/{sess.id}/answer/1", data={"choice": ["0", "1"]})   # two options at once
    assert InterviewAnswer.query.count() == 0


def test_correct_answer_is_scored_correct(logged_in):
    sess = start_interview(logged_in)
    q = sess.questions[0]
    resp = answer(logged_in, sess.id, 1, q.correct_index)
    assert resp.status_code == 302 and f"/feedback/1" in resp.headers["Location"]
    ans = InterviewAnswer.query.one()
    assert ans.is_correct is True and ans.selected_index == q.correct_index and ans.text == q.options[q.correct_index]
    assert AnswerEvaluation.query.one().score == 10.0
    page = logged_in.get(f"/interview/{sess.id}/feedback/1")
    assert b"Correct!" in page.data and b"Topic to revise" not in page.data and b"Why this is the answer" in page.data


def test_wrong_answer_is_scored_incorrect_with_correct_answer_and_topic(logged_in):
    sess = start_interview(logged_in)
    q = sess.questions[0]
    answer(logged_in, sess.id, 1, (q.correct_index + 1) % 4)
    ans = InterviewAnswer.query.one()
    assert ans.is_correct is False and AnswerEvaluation.query.one().score == 0.0
    html = logged_in.get(f"/interview/{sess.id}/feedback/1").get_data(as_text=True)
    assert "Incorrect" in html and "Topic to revise" in html and "Why this is the answer" in html
    assert f"The correct answer is {'ABCD'[q.correct_index]}" in html
    assert html.count("is-correct") >= 1 and html.count("is-wrong") >= 1


def test_browser_cannot_override_the_correct_answer_or_score(logged_in):
    sess = start_interview(logged_in)
    q = sess.questions[0]
    wrong = (q.correct_index + 1) % 4
    answer(logged_in, sess.id, 1, wrong, is_correct="1", correct="1", correct_index=wrong, score="10", marks="10")
    assert InterviewAnswer.query.one().is_correct is False
    assert db.session.get(InterviewQuestion, q.id).correct_index == q.correct_index


def test_same_question_cannot_be_submitted_twice(logged_in):
    sess = start_interview(logged_in)
    q = sess.questions[0]
    answer(logged_in, sess.id, 1, (q.correct_index + 1) % 4)
    resp = logged_in.post(f"/interview/{sess.id}/answer/1", data={"choice": q.correct_index}, follow_redirects=True)
    assert b"already answered" in resp.data
    assert InterviewAnswer.query.count() == 1 and InterviewAnswer.query.one().is_correct is False   # first answer stands
    assert logged_in.get(f"/interview/{sess.id}?q=1").status_code == 302   # an answered question never shows the form again


def test_selected_answer_stays_visible_after_submitting(logged_in):
    sess = start_interview(logged_in)
    q = sess.questions[0]
    pick = (q.correct_index + 2) % 4
    answer(logged_in, sess.id, 1, pick)
    html = logged_in.get(f"/interview/{sess.id}/feedback/1").get_data(as_text=True)
    assert "Your answer" in html and f"You chose {'ABCD'[pick]}" in html
    assert InterviewAnswer.query.one().selected_index == pick


def test_next_question_and_progress_bar(logged_in):
    sess = start_interview(logged_in)
    for pos in (1, 2, 3):
        answer(logged_in, sess.id, pos, 0)
    feedback = logged_in.get(f"/interview/{sess.id}/feedback/3").get_data(as_text=True)
    assert "Next question" in feedback and f"?q=4" in feedback and 'data-value="30.0"' in feedback
    nxt = logged_in.get(f"/interview/{sess.id}?q=4").get_data(as_text=True)
    assert "Question <b>4</b> of 10" in nxt and "3 answered" in nxt and 'data-value="30.0"' in nxt
    assert logged_in.get(f"/interview/{sess.id}").status_code == 200          # no ?q= -> first unanswered question
    assert logged_in.get(f"/interview/{sess.id}?q=11").status_code == 404     # outside the interview
    last = logged_in.get(f"/interview/{sess.id}?q=10").get_data(as_text=True)
    assert "← Previous" in last and "Skip →" not in last


# --------------------------------------------------------------------------------- finishing and scoring
@pytest.mark.parametrize("correct,expected", [(8, 80.0), (6, 60.0), (10, 100.0), (0, 0.0)])
def test_final_score_is_correct_over_total_times_100(logged_in, correct, expected):
    sess = start_interview(logged_in)
    answer_all(logged_in, sess, correct_positions=set(range(1, correct + 1)))
    page = finish(logged_in, sess.id)
    sess = fresh(sess.id)
    assert sess.status == "completed" and sess.completed_at is not None
    assert sess.correct_count == correct and sess.incorrect_count == 10 - correct and sess.score_pct == expected
    assert sess.avg_score == expected / 10 and sess.report["unanswered"] == 0
    assert f"Final score: {expected:g}%".encode() in page.data and b"Interview completed" in page.data


def test_finishing_early_counts_skipped_questions_as_unanswered(logged_in):
    sess = start_interview(logged_in)
    answer_all(logged_in, sess, correct_positions={1, 2, 3}, skip_positions=set(range(5, 11)))   # 4 answered, 3 right
    page = finish(logged_in, sess.id)
    sess = fresh(sess.id)
    assert sess.score_pct == 30.0 and sess.correct_count == 3 and sess.incorrect_count == 1
    assert sess.report["answered"] == 4 and sess.report["unanswered"] == 6
    assert b"Unanswered" in page.data and b"never counted as correct" in page.data


def test_cannot_finish_without_answers(logged_in):
    sess = start_interview(logged_in)
    resp = finish(logged_in, sess.id)
    assert b"Answer at least one question" in resp.data and fresh(sess.id).status == "in_progress"


def test_report_shows_every_required_item(logged_in):
    sess = start_interview(logged_in, role="Data Analyst", topics="")
    answer_all(logged_in, sess, correct_positions={1, 2, 3, 4, 5, 6}, skip_positions={9, 10})
    html = finish(logged_in, sess.id).get_data(as_text=True)
    for text in ("Data Analyst", "Total questions", "Answered", "Correct", "Incorrect", "Unanswered", "Final score: 60%",
                 "Strongest topics", "Weakest topics", "Recommended topics to revise", "Review all questions", "Start another interview",
                 'role="progressbar"', "doughnut"):
        assert text in html, text


def test_review_is_locked_until_the_interview_is_finished(logged_in):
    sess = start_interview(logged_in)
    answer(logged_in, sess.id, 1, 0)
    early = logged_in.get(f"/interview/{sess.id}/review")
    assert early.status_code == 302 and "/review" not in early.headers["Location"]        # would reveal unanswered answers
    finish(logged_in, sess.id)
    page = logged_in.get(f"/interview/{sess.id}/review")
    html = page.get_data(as_text=True)
    assert page.status_code == 200 and html.count('class="review-item"') == 10 and "Explanation:" in html


def test_no_answers_after_the_interview_is_completed(logged_in):
    sess = start_interview(logged_in)
    answer(logged_in, sess.id, 1, 0)
    finish(logged_in, sess.id)
    resp = answer(logged_in, sess.id, 2, 0)
    assert resp.status_code == 302 and InterviewAnswer.query.count() == 1


def test_report_is_saved_and_available_after_logout_and_login(client):
    register(client)
    sess = start_interview(client)
    answer_all(client, sess, correct_positions=set(range(1, 8)))
    finish(client, sess.id)
    logout(client)
    assert client.get(f"/interview/{sess.id}/report").status_code in (302, 401)            # login required
    login(client)
    page = client.get(f"/interview/{sess.id}/report")
    assert page.status_code == 200 and b"Final score: 70%" in page.data
    assert fresh(sess.id).score_pct == 70.0


def test_all_answered_questions_open_the_report_automatically(logged_in):
    sess = start_interview(logged_in)
    answer_all(logged_in, sess, correct_positions={1})
    page = logged_in.get(f"/interview/{sess.id}/report")
    assert page.status_code == 200 and fresh(sess.id).status == "completed" and b"Final score: 10%" in page.data


# --------------------------------------------------------------------------------- data ownership
def test_another_user_cannot_answer_view_or_review(client, second_client):
    register(client, email="a@example.com")
    sess = start_interview(client)
    answer(client, sess.id, 1, 0)
    finish(client, sess.id)
    register(second_client, name="Other", email="b@example.com")
    for url in (f"/interview/{sess.id}", f"/interview/{sess.id}/report", f"/interview/{sess.id}/review", f"/interview/{sess.id}/feedback/1"):
        assert second_client.get(url).status_code == 404, url
    assert second_client.post(f"/interview/{sess.id}/answer/2", data={"choice": "0"}).status_code == 404
    assert second_client.post(f"/interview/{sess.id}/finish").status_code == 404
    assert InterviewAnswer.query.count() == 1


# --------------------------------------------------------------------------------- other modules keep working
def test_other_modules_still_work_after_an_mcq_interview(logged_in):
    rid = upload_resume(logged_in)
    assert evaluate(logged_in, rid).status_code in (301, 302)
    sess = start_interview(logged_in, resume_id=rid)
    assert sess.resume_id == rid and sess.evaluation_id is not None
    answer_all(logged_in, sess, correct_positions={1, 2, 3, 4, 5})
    finish(logged_in, sess.id)
    for url in ("/dashboard", "/history", "/career/", "/skills/", "/resume/upload", "/interview/", "/profile"):
        assert logged_in.get(url).status_code == 200, url
    assert b"50%" in logged_in.get("/interview/").data


def test_old_typed_answer_interviews_are_still_readable(logged_in):
    user = User.query.one()
    old = InterviewSession(user_id=user.id, job_role="Old Role", interview_type="technical", difficulty="beginner", num_questions=1,
                           quiz_format="text", status="completed", completed_at=utcnow(), avg_score=6.0,
                           report={"total_questions": 1, "answered": 1, "avg_score": 6.0, "percentage": 60.0, "strongest": [], "weakest": [],
                                   "frequent_missing": [], "rubric_avg": {"relevance": 6, "correctness": 6, "completeness": 6, "clarity": 6, "examples": 6},
                                   "per_question": [{"topic": "SQL", "score": 6.0}], "recommendations": ["Keep practising."]})
    question = InterviewQuestion(position=1, text="What is a join?", qtype="technical", difficulty="beginner", topic="SQL")
    old.questions.append(question)
    answer_row = InterviewAnswer(text="It combines tables.")
    answer_row.evaluation = AnswerEvaluation(score=6.0, relevance=6, correctness=6, completeness=6, clarity=6, examples=6, mode="local",
                                             strengths=["Clear"], weaknesses=["Short"], suggestions=["Add an example"], sample_answer="A join combines rows.",
                                             missing_concepts=[], topics_to_revise=[], follow_ups=[])
    question.answer = answer_row
    db.session.add(old)
    db.session.commit()
    assert logged_in.get(f"/interview/{old.id}/report").status_code == 200
    assert logged_in.get(f"/interview/{old.id}/feedback/1").status_code == 200
    assert logged_in.get(f"/interview/{old.id}").status_code == 302                 # read-only: cannot be taken again
    assert logged_in.get("/interview/").status_code == 200 and logged_in.get("/history").status_code == 200
    assert logged_in.post(f"/interview/{old.id}/delete").status_code == 302 and InterviewSession.query.count() == 0


# --------------------------------------------------------------------------------- AI mode and fallbacks
def _ai_reply(n):
    return json.dumps({"questions": [{"text": f"Which option is right for AI question {i}?", "type": "technical", "topic": "SQL",
                                      "options": [f"right {i}", f"wrong {i} a", f"wrong {i} b", f"wrong {i} c"], "correct_index": 0,
                                      "explanation": f"Because right {i} is right."} for i in range(n)]})


def test_valid_ai_questions_are_used_and_the_right_answer_survives_shuffling(app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: _ai_reply(12))
    questions, mode, note = generate_questions("Data Analyst", "technical", "intermediate", 10, answer_format="mcq")
    assert mode == "openai" and note is None and len(questions) == 10
    for q in questions:
        assert q["options"][q["correct_index"]].startswith("right ") and len(set(q["options"])) == 4


def test_incomplete_ai_reply_is_topped_up_so_the_interview_is_never_short(app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: _ai_reply(4))
    questions, mode, _note = generate_questions("Data Analyst", "technical", "intermediate", 10, answer_format="mcq")
    assert len(questions) == 10 and len({q["text"] for q in questions}) == 10
    assert all(len(q["options"]) == 4 for q in questions)


def test_garbage_ai_reply_falls_back_to_the_local_bank(app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: "I cannot help with that")
    questions, mode, note = generate_questions("Data Analyst", "technical", "intermediate", 10, answer_format="mcq")
    assert mode == "local" and len(questions) == 10 and "unavailable" in note and "test-key" not in note


# --------------------------------------------------------------------------------- database update
def test_upgrade_adds_missing_columns_keeps_existing_rows_and_is_repeatable(tmp_path):
    from sqlalchemy import create_engine, text
    from app.migrations import NEW_COLUMNS, missing_columns, upgrade_schema

    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:       # a database from BEFORE the multiple-choice update
        conn.execute(text("CREATE TABLE interview_sessions (id INTEGER PRIMARY KEY, job_role VARCHAR(150))"))
        conn.execute(text("CREATE TABLE interview_questions (id INTEGER PRIMARY KEY, text TEXT)"))
        conn.execute(text("CREATE TABLE interview_answers (id INTEGER PRIMARY KEY, text TEXT)"))
        conn.execute(text("CREATE TABLE answer_evaluations (id INTEGER PRIMARY KEY, score FLOAT)"))
        conn.execute(text("CREATE TABLE resumes (id INTEGER PRIMARY KEY, raw_text TEXT)"))
        conn.execute(text("INSERT INTO interview_sessions (id, job_role) VALUES (1, 'Old interview')"))
        conn.execute(text("INSERT INTO interview_answers (id, text) VALUES (1, 'my typed answer')"))
    assert len(missing_columns(engine)) == len(NEW_COLUMNS)
    added = upgrade_schema(engine)
    assert len(added) == len(NEW_COLUMNS) and missing_columns(engine) == []
    with engine.connect() as conn:
        row = conn.execute(text("SELECT job_role, quiz_format, correct_count FROM interview_sessions")).one()
        assert tuple(row) == ("Old interview", "text", None)            # old interviews are marked as the old format
        assert conn.execute(text("SELECT text FROM interview_answers")).scalar() == "my typed answer"
    assert upgrade_schema(engine) == []                                  # running it again changes nothing


def test_every_migration_column_exists_on_the_models(app):
    from app.migrations import NEW_COLUMNS
    for table, column, _ddl in NEW_COLUMNS:
        assert column in db.metadata.tables[table].c, (table, column)
