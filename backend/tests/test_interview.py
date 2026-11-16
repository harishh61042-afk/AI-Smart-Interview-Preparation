"""Legacy open-ended generator/evaluator (kept for old interviews), AI-response validation and local fallbacks.

The multiple-choice interview is tested in test_mcq_logic.py (rules) and test_mcq_flow.py (web flow + database)."""
import json

import pytest

from app.models import AnswerEvaluation, InterviewAnswer, InterviewQuestion, InterviewSession
from app.services import ai_provider
from app.services.answer_evaluator import (DEFAULT_WEIGHTS, SOFT_WEIGHTS, build_interview_report, evaluate_answer,
                                           evaluate_local)
from app.services.interview_generator import generate_local_questions, generate_questions

SQL_Q = {"text": "What is the difference between INNER JOIN and LEFT JOIN?", "qtype": "technical", "difficulty": "intermediate",
         "topic": "SQL", "key_concepts": ["inner join|matching rows", "left join|all rows from the left", "null", "example"],
         "expected_answer": "INNER JOIN returns matching rows; LEFT JOIN returns all left rows with NULLs when unmatched.", "follow_up": ""}
STAR_Q = {"text": "Tell me about a time you resolved a conflict in a team.", "qtype": "behavioral", "difficulty": "intermediate",
          "topic": "Conflict", "key_concepts": [], "expected_answer": "Use STAR.", "follow_up": ""}


# ---------------------------------------------------------------- question generation
def test_generates_requested_number_of_unique_questions():
    qs = generate_local_questions("Python Developer", "mixed", "intermediate", 8, seed=3)
    assert len(qs) == 8 and len({q["text"] for q in qs}) == 8
    for q in qs:
        assert q["text"] and q["qtype"] in ("technical", "hr", "behavioral", "project") and q["difficulty"] in ("beginner", "intermediate", "advanced")


def test_technical_interview_uses_selected_topic():
    qs = generate_local_questions("Backend Developer", "technical", "intermediate", 5, topics=["SQL"], seed=1)
    assert any("sql" in (q["topic"] or "").lower() or "sql" in q["text"].lower() for q in qs)
    assert all(q["qtype"] in ("technical", "project") for q in qs)


def test_hr_interview_has_no_technical_questions():
    qs = generate_local_questions("Any Role", "hr", "beginner", 5, seed=2)
    assert qs and all(q["qtype"] in ("hr", "behavioral") for q in qs)


def test_project_questions_use_resume_projects():
    qs = generate_local_questions("Developer", "technical", "intermediate", 8, project_titles=["Library Management System"], seed=1)
    assert any(q["qtype"] == "project" and "Library Management System" in q["text"] for q in qs)


def test_missing_skills_influence_the_questions():
    qs = generate_local_questions("Developer", "technical", "intermediate", 6, missing_skills=["Docker"], seed=5)
    assert any("docker" in (q["topic"] or "").lower() or "docker" in q["text"].lower() for q in qs)


# ------------------------------------------------------------------ answer evaluation
def test_rubric_weights_sum_to_one():
    assert sum(DEFAULT_WEIGHTS.values()) == pytest.approx(1.0) and sum(SOFT_WEIGHTS.values()) == pytest.approx(1.0)
    assert DEFAULT_WEIGHTS == {"relevance": 0.25, "correctness": 0.30, "completeness": 0.20, "clarity": 0.15, "examples": 0.10}


def test_good_answer_scores_higher_than_poor_answer():
    good = evaluate_local(SQL_Q, "An INNER JOIN returns only the matching rows from both tables, while a LEFT JOIN returns all rows from the "
                                 "left table and fills NULL when there is no match. For example, in my project I used a LEFT JOIN to list "
                                 "students with no marks.")
    poor = evaluate_local(SQL_Q, "I am not sure.")
    assert 0 <= poor["score"] < good["score"] <= 10
    assert good["mode"] == "local" and poor["missing_concepts"]


def test_evaluation_has_all_feedback_parts():
    result = evaluate_local(SQL_Q, "A join combines rows from two tables.")
    for key in ("score", "relevance", "correctness", "completeness", "clarity", "examples", "strengths", "weaknesses",
                "missing_concepts", "suggestions", "sample_answer", "topics_to_revise", "follow_ups"):
        assert key in result
    assert result["sample_answer"] and result["weaknesses"] and result["suggestions"]


def test_behavioral_answer_is_scored_on_structure_and_examples():
    star = ("In my final-year project our team disagreed about the database design. My task was to find a solution, so I organised a meeting, "
            "listed the pros and cons and we chose MySQL. As a result we finished two weeks early, and I learned to listen first. "
            "For example, I wrote the decision in our project notes.")
    assert evaluate_local(STAR_Q, star)["score"] > evaluate_local(STAR_Q, "I never have conflicts.")["score"]


def test_very_short_answers_cannot_score_high():
    assert evaluate_local(SQL_Q, "join")["score"] <= 2.0


# ------------------------------------------------------- AI responses and local fallback
def test_invalid_json_from_ai_is_rejected():
    for bad in ("", "not json at all", None, "{broken"):
        with pytest.raises(ai_provider.AIError):
            ai_provider.parse_json_response(bad)


def test_json_in_markdown_fences_is_parsed():
    assert ai_provider.parse_json_response('```json\n{"a": 1}\n```') == {"a": 1}


def test_ai_evaluation_validation():
    good = {"score": 7, "relevance": 8, "correctness": 7, "completeness": 6, "clarity": 7, "examples": 5,
            "strengths": ["Clear"], "weaknesses": ["Short"], "missing_concepts": [], "suggestions": ["Add example"], "sample_answer": "x"}
    assert ai_provider.validate_ai_evaluation(good)["score"] == 7.0
    for broken in ({**good, "score": 42}, {**good, "score": "abc"}, {"relevance": 5}, [], {**good, "strengths": [], "weaknesses": []}):
        with pytest.raises(ai_provider.AIError):
            ai_provider.validate_ai_evaluation(broken)


def test_ai_question_validation_cleans_and_deduplicates():
    data = {"questions": [{"text": "What is Flask?", "type": "technical"}, {"text": "what is flask?", "type": "technical"},
                          {"text": "", "type": "hr"}, {"text": "Why do you want this job?", "type": "weird-type"}]}
    cleaned = ai_provider.validate_ai_questions(data, 5)
    assert [q["text"] for q in cleaned] == ["What is Flask?", "Why do you want this job?"]
    assert cleaned[1]["qtype"] == "technical"
    with pytest.raises(ai_provider.AIError):
        ai_provider.validate_ai_questions({"questions": "nope"}, 3)


def test_redaction_removes_contact_details():
    text = ai_provider.redact_personal_info("Mail me at priya.sharma@example.com or +91 98765 43210, github.com/priya")
    assert "@" not in text and "98765" not in text and "github.com" not in text


def test_local_mode_when_no_ai_configured(app):
    app.config["AI_PROVIDER"] = "local"
    assert ai_provider.get_ai_status()["active"] is False
    result, note = evaluate_answer(SQL_Q, "A join combines tables.")
    assert result["mode"] == "local" and note is None
    questions, mode, note = generate_questions("Developer", "technical", "beginner", 3)
    assert mode == "local" and len(questions) == 10   # the minimum interview length


def test_provider_without_api_key_falls_back_to_local(app):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="")
    status = ai_provider.get_ai_status()
    assert status["active"] is False and "no API key" in status["label"]


def test_invalid_ai_reply_falls_back_to_local_evaluation(app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: "this is not json")
    result, note = evaluate_answer(SQL_Q, "An inner join returns matching rows.")
    assert result["mode"] == "local" and note and "unavailable" in note


def test_ai_network_error_falls_back_for_questions(app, monkeypatch):
    app.config.update(AI_PROVIDER="gemini", GEMINI_API_KEY="test-key")

    def boom(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(ai_provider, "_call_gemini", boom)
    questions, mode, note = generate_questions("Developer", "technical", "beginner", 3)
    assert mode == "local" and len(questions) == 10 and "unavailable" in note
    assert "test-key" not in note  # keys never leak into messages


def test_valid_ai_reply_is_used_but_score_is_recomputed_from_rubric(app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    reply = {"score": 10, "relevance": 4, "correctness": 4, "completeness": 4, "clarity": 4, "examples": 4,
             "strengths": ["ok"], "weaknesses": ["weak"], "missing_concepts": ["null"], "suggestions": ["more"], "sample_answer": "sample"}
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: json.dumps(reply))
    result, note = evaluate_answer(SQL_Q, "An inner join returns matching rows.")
    assert result["mode"] == "openai" and note is None
    assert result["score"] == pytest.approx(4.0, abs=0.1)  # not the AI's claimed 10


# --------------------------------------------------------------------------- report
def test_report_is_calculated_from_real_answers():
    items = [{"topic": "SQL", "qtype": "technical", "evaluation": {"score": 8.0, "relevance": 8, "correctness": 8, "completeness": 8,
                                                                    "clarity": 8, "examples": 8, "missing_concepts": []}},
             {"topic": "Python", "qtype": "technical", "evaluation": {"score": 4.0, "relevance": 4, "correctness": 4, "completeness": 4,
                                                                       "clarity": 4, "examples": 4, "missing_concepts": ["decorators"]}}]
    report = build_interview_report(items, total_questions=4)
    assert report["answered"] == 2 and report["total_questions"] == 4
    assert report["avg_score"] == 6.0 and report["percentage"] == 60.0
    assert [s["topic"] for s in report["strongest"]] == ["SQL"] and [w["topic"] for w in report["weakest"]] == ["Python"]
    assert report["frequent_missing"][0]["concept"] == "decorators"
    assert any("skipped 2" in r for r in report["recommendations"])


def test_report_with_no_answers():
    assert build_interview_report([], 5)["avg_score"] == 0.0


