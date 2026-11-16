"""Written-answer rules that need no database: mixed generation, evaluation, AI validation/fallback, scoring."""
import json

import pytest

from app.services import ai_provider, quiz, written_bank, written_evaluator
from app.services.interview_generator import (clamp_count, generate_local_mixed, generate_questions, written_target)

TYPES = ("technical", "mixed", "hr", "behavioral")
Q_HR = {"text": "Tell me about yourself.", "qtype": "hr", "difficulty": "beginner", "topic": "Introduction",
        "key_concepts": ["education|studying|degree|student", "skills|technologies|technical"], "expected_answer": "A short summary.", "follow_up": ""}
GOOD = ("I am a final year computer science student with a degree focus on web development. My main skills are Python, Flask and SQL, "
        "and for example I built a library management project where I designed the database. I am looking for a backend role to grow.")


# ------------------------------------------------------------------ the question bank and the mix
def test_written_bank_is_complete_and_unique():
    texts = [q["text"] for q in written_bank.WRITTEN_HR + written_bank.WRITTEN_TECH]
    assert len(texts) == len(set(texts)) and len(written_bank.WRITTEN_HR) >= 25
    for q in written_bank.WRITTEN_HR:
        assert q["qtype"] in ("hr", "behavioral") and q["key_concepts"] and q["expected_answer"]


def test_hr_interviews_contain_written_questions_and_mcqs():
    for seed in range(10):
        qs = generate_local_mixed("Data Analyst", "hr", "intermediate", 10, seed=seed)
        kinds = [q["kind"] for q in qs]
        assert kinds.count("written") >= 4 and kinds.count("mcq") >= 4, kinds
        assert all(q["qtype"] in ("hr", "behavioral") for q in qs if q["kind"] == "written")


def test_every_type_and_format_gives_enough_unique_valid_questions():
    for role in ("Data Analyst", "Python Developer", "Chef"):
        for kind in TYPES:
            for fmt in ("auto", "mcq", "written"):
                for n in (None, 3, 10, 15, 20):
                    qs = generate_local_mixed(role, kind, "intermediate", n, answer_format=fmt, seed=7)
                    label = (role, kind, fmt, n)
                    assert len(qs) == clamp_count(n) and len({q["text"] for q in qs}) == len(qs), label
                    for q in qs:
                        if q["kind"] == "mcq":
                            assert len(q["options"]) == 4 and len(set(q["options"])) == 4 and 0 <= q["correct_index"] <= 3, label
                        else:
                            assert q["kind"] == "written" and q["text"] and "options" not in q, label
                    kinds = {q["kind"] for q in qs}
                    assert kinds == {"mcq"} if fmt == "mcq" else kinds == {"written"} if fmt == "written" else True, label


def test_auto_mix_shares_and_mixed_order():
    assert written_target("hr", "auto", 10) == 5 and written_target("mixed", "auto", 10) == 3
    assert written_target("technical", "auto", 10) == 2 and written_target("technical", "mcq", 10) == 0
    assert written_target("hr", "written", 12) == 12
    qs = generate_local_mixed("Data Analyst", "hr", "intermediate", 10, seed=1)
    positions = [i for i, q in enumerate(qs) if q["kind"] == "written"]   # spread out, not bunched at the end
    assert positions[0] < 5 and positions[-1] > 4


def test_unknown_answer_format_falls_back_to_auto():
    qs = generate_local_mixed("Python Developer", "hr", "intermediate", 10, answer_format="nonsense", seed=2)
    assert {q["kind"] for q in qs} == {"mcq", "written"}


def test_generate_questions_returns_mixed_list_locally(app):
    qs, mode, note = generate_questions("Data Analyst", "hr", "intermediate", 10)
    assert mode == "local" and note is None and len(qs) == 10 and {q["kind"] for q in qs} == {"mcq", "written"}


# ------------------------------------------------------------------ evaluation
def test_local_evaluation_scores_three_criteria_and_rewards_a_good_answer():
    good, note = written_evaluator.evaluate_written(Q_HR, GOOD)
    assert note is None and good["mode"] == "local"
    assert set(("relevance", "completeness", "communication", "score", "strengths", "weaknesses", "suggestions")) <= set(good)
    for k in ("relevance", "completeness", "communication", "score"):
        assert 0 <= good[k] <= 10
    assert good["score"] == written_evaluator.overall(good["relevance"], good["completeness"], good["communication"]) or good["score"] <= 4
    weak, _ = written_evaluator.evaluate_written(Q_HR, "idk")
    off, _ = written_evaluator.evaluate_written(Q_HR, "The weather is nice and pizza tastes great today because cheese melts well in ovens.")
    assert good["score"] > off["score"] and good["score"] > weak["score"] and weak["score"] <= 2.0
    assert good["score"] >= written_evaluator.PASS_SCORE


def test_overall_formula_and_verdicts():
    assert written_evaluator.overall(10, 10, 10) == 10.0 and written_evaluator.overall(0, 0, 0) == 0.0
    assert written_evaluator.overall(8, 6, 4) == round(8 * .35 + 6 * .35 + 4 * .30, 1)
    assert written_evaluator.overall(99, 99, 99) == 10.0                      # never above 10
    assert [written_evaluator.verdict(s) for s in (9, 7, 5, 1)] == ["Strong answer", "Good answer", "Needs improvement", "Weak answer"]


def test_clean_answer_normalises_and_limits_length():
    assert written_evaluator.clean_answer("  hello \n\n world  ") == "hello world" and written_evaluator.clean_answer(None) == ""
    assert len(written_evaluator.clean_answer("a" * 10000)) == written_evaluator.MAX_ANSWER_CHARS


# ------------------------------------------------------------------ AI provider
AI_OK = {"relevance": 8, "completeness": 6, "communication": 9, "strengths": ["Clear"], "weaknesses": ["Short"],
         "suggestions": ["Add an example"], "sample_answer": "A model answer.", "score": 10}


def test_ai_evaluation_is_used_and_the_server_computes_the_score(app, monkeypatch):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    sent = {}
    monkeypatch.setattr(ai_provider, "_call_openai", lambda key, model, system, prompt, timeout: sent.update(p=prompt) or json.dumps(AI_OK))
    ev, note = written_evaluator.evaluate_written(Q_HR, "My email is me@example.com and I like Python. " + GOOD)
    assert note is None and ev["mode"] == "openai"
    assert (ev["relevance"], ev["completeness"], ev["communication"]) == (8.0, 6.0, 9.0)
    assert ev["score"] == written_evaluator.overall(8, 6, 9) != 10                 # the AI's own "score" is ignored
    assert "me@example.com" not in sent["p"] and "[email]" in sent["p"]            # personal data is redacted
    assert "test-key" not in json.dumps(ev)


@pytest.mark.parametrize("reply", ["not json at all", json.dumps({"relevance": 11, "completeness": 5, "communication": 5, "strengths": ["x"]}),
                                   json.dumps({"relevance": 5, "completeness": 5, "strengths": ["x"]}),
                                   json.dumps({"relevance": 5, "completeness": 5, "communication": 5}), "[]", ""])
def test_bad_ai_replies_fall_back_to_the_local_rubric(app, monkeypatch, reply):
    app.config.update(AI_PROVIDER="openai", OPENAI_API_KEY="test-key")
    monkeypatch.setattr(ai_provider, "_call_openai", lambda *a, **k: reply)
    ev, note = written_evaluator.evaluate_written(Q_HR, GOOD)
    assert ev["mode"] == "local" and note and "unavailable" in note and "test-key" not in note


def test_ai_exception_falls_back_to_local(app, monkeypatch):
    app.config.update(AI_PROVIDER="gemini", GEMINI_API_KEY="k")
    def boom(*a, **k):
        raise TimeoutError("slow")
    monkeypatch.setattr(ai_provider, "_call_gemini", boom)
    ev, note = written_evaluator.evaluate_written(Q_HR, GOOD)
    assert ev["mode"] == "local" and note


# ------------------------------------------------------------------ scoring with written answers
def _row(i, kind, answered=True, correct=True, score=None, topic="HR"):
    row = {"position": i, "topic": topic, "qtype": "hr", "difficulty": "beginner", "kind": kind, "answered": answered, "correct": correct}
    if kind == "written" and answered:
        row.update(score=score, points=score / 10, relevance=score, completeness=score, communication=score)
    return row


def test_mixed_score_gives_partial_marks_for_written_answers():
    rows = [_row(i, "mcq") for i in range(1, 6)] + [_row(i, "written", score=7.0) for i in range(6, 11)]
    r = quiz.build_quiz_report(rows, 10)
    assert r["percentage"] == 85.0 and r["points"] == 8.5          # (5 + 5 x 0.7) / 10 x 100
    assert r["correct"] == 10 and r["written"]["avg_score"] == 7.0 and r["written"]["communication"] == 7.0
    assert "8.5 of 10" in r["summary"] and r["per_question"][5]["score"] == 7.0 and r["per_question"][0]["kind"] == "mcq"


def test_weak_written_answer_counts_as_incorrect_and_unanswered_earns_nothing():
    rows = [_row(1, "mcq"), _row(2, "written", correct=False, score=3.0), _row(3, "written", answered=False, correct=False)]
    r = quiz.build_quiz_report(rows, 3)
    assert (r["correct"], r["incorrect"], r["unanswered"]) == (1, 1, 1) and r["percentage"] == round((1 + .3) / 3 * 100, 1)
    assert any("Written answers" in rec for rec in r["recommendations"])


def test_mcq_only_reports_are_unchanged():
    rows = [{"position": i, "topic": "SQL", "qtype": "technical", "difficulty": "beginner", "answered": True, "correct": i <= 8} for i in range(1, 11)]
    r = quiz.build_quiz_report(rows, 10)
    assert r["percentage"] == 80.0 and r["written"] is None and "8 of 10" in r["summary"]
