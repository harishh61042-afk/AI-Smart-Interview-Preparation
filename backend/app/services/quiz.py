"""Scoring and reporting for the multiple-choice mock interview.

Nothing in this module touches the database or the browser: the routes pass in what is stored in the
database and these functions do the arithmetic, so the rules are easy to test and cannot be changed by
anything the browser sends.

    Correct Answers   = number of correctly answered questions
    Incorrect Answers = number of wrongly answered questions
    Unanswered        = total questions - answered questions   (no marks, never counted as correct)
    Final Score (%)   = Correct Answers / Total Questions x 100

Mixed interviews (multiple choice + written answers): a multiple-choice question is worth 1 point when correct, 0 when
wrong. A written answer is worth score/10 of a point (a 7/10 answer earns 0.7), where score comes from the evaluation
(relevance, completeness, communication). A written answer scoring at least WRITTEN_PASS counts as "correct" in the
Correct / Incorrect tiles. Then:  Final Score (%) = total points / Total Questions x 100  - identical to the formula
above when every question is multiple choice.
"""

MIN_QUESTIONS = 10       # a new interview never starts with fewer questions than this
DEFAULT_QUESTIONS = 10
MAX_QUESTIONS = 20
OPTION_COUNT = 4
LETTERS = "ABCD"
WRITTEN_PASS = 6.0       # written answers scoring >= 6/10 count as correct in the tiles
STRONG_THRESHOLD = 70.0  # a topic is "strong" when at least this % of its answered questions were correct


def parse_choice(raw, option_count=OPTION_COUNT):
    """Return the selected option index (0..option_count-1) or None when the value is missing or invalid.

    The browser sends the position of the chosen option as text. Anything else - an empty form, a letter,
    a negative or oversized number, several values joined together - is rejected.
    """
    if raw is None:
        return None
    raw = str(raw).strip()
    if not raw.isascii() or not raw.isdigit():
        return None
    index = int(raw)
    return index if 0 <= index < option_count else None


def grade(selected_index, correct_index):
    """True only when the stored correct option was selected. Both values come from the database/parse_choice."""
    return selected_index is not None and correct_index is not None and selected_index == correct_index


def percentage(correct, total):
    return round(correct / total * 100, 1) if total else 0.0


def performance_level(pct):
    if pct >= 90:
        return "Outstanding", "You are interview-ready on these topics. Try a harder difficulty next."
    if pct >= 75:
        return "Strong", "A strong result. Revise the few topics below to make it even better."
    if pct >= 60:
        return "Good", "A good base. Focus on the weaker topics below before your next attempt."
    if pct >= 40:
        return "Developing", "You know some of the material. Study the topics below, then retake the interview."
    return "Needs more practice", "Start with the fundamentals of the topics below, then try again."


def row_points(r):
    """Marks earned by one row: 0 when unanswered, otherwise 1/0 for multiple choice or score/10 for a written answer."""
    if not r["answered"]:
        return 0.0
    if r.get("points") is not None:
        return max(0.0, min(1.0, float(r["points"])))
    return 1.0 if r["correct"] else 0.0


def _avg(values):
    return round(sum(values) / len(values), 1) if values else None


def written_summary(rows):
    """Averages of the written answers (None when there are none): used by the report and the AI-feedback card."""
    written = [r for r in rows if r.get("kind") == "written"]
    answered = [r for r in written if r["answered"]]
    if not written:
        return None
    return {"total": len(written), "answered": len(answered),
            "avg_score": _avg([r.get("score", 0) for r in answered]),
            "relevance": _avg([r.get("relevance", 0) for r in answered]),
            "completeness": _avg([r.get("completeness", 0) for r in answered]),
            "communication": _avg([r.get("communication", 0) for r in answered])}


def build_quiz_report(rows, total_questions):
    """Summarise an interview from what is stored in the database.

    rows: one dict per question - {position, topic, qtype, difficulty, answered (bool), correct (bool)}
          plus, for written answers: kind="written", score (0-10), relevance, completeness, communication.
    Returns a JSON-serialisable dict that is saved with the interview, so the report is identical every time it is opened.
    """
    total = int(total_questions)
    answered = sum(1 for r in rows if r["answered"])
    correct = sum(1 for r in rows if r["answered"] and r["correct"])
    incorrect = answered - correct
    unanswered = total - answered
    points = sum(row_points(r) for r in rows)
    pct = round(points / total * 100, 1) if total else 0.0
    mcq_rows = [r for r in rows if r.get("kind") != "written"]
    written = written_summary(rows)

    by_topic = {}
    for r in rows:
        t = by_topic.setdefault(r.get("topic") or "General", {"topic": r.get("topic") or "General", "asked": 0, "answered": 0, "correct": 0, "points": 0.0})
        t["asked"] += 1
        if r["answered"]:
            t["answered"] += 1
            t["points"] += row_points(r)
            if r["correct"]:
                t["correct"] += 1
    topics = []
    for t in sorted(by_topic.values(), key=lambda x: x["topic"]):
        t["accuracy"] = round(t["points"] / t["answered"] * 100, 1) if t["answered"] else None
        t["points"] = round(t["points"], 2)
        topics.append(t)

    attempted = [t for t in topics if t["answered"]]
    strongest = sorted((t for t in attempted if t["accuracy"] >= STRONG_THRESHOLD), key=lambda t: (-t["accuracy"], -t["answered"], t["topic"]))[:3]
    weakest = sorted((t for t in attempted if t["accuracy"] < STRONG_THRESHOLD), key=lambda t: (t["accuracy"], -t["answered"], t["topic"]))[:3]
    not_attempted = [t["topic"] for t in topics if not t["answered"]]
    revise = list(dict.fromkeys([t["topic"] for t in weakest] + not_attempted))

    level, message = performance_level(pct)
    recs = [f"Revise {t['topic']}: {t['correct']} of {t['answered']} answered correctly." if all(r.get("kind") != "written" for r in rows if (r.get("topic") or "General") == t["topic"])
            else f"Revise {t['topic']}: your answers there scored {t['accuracy']:g}% on average." for t in weakest]
    recs += [f"No {t} question was answered. Practise it before the real interview." for t in not_attempted]
    if written and written["answered"]:
        if (written["relevance"] or 0) < 6:
            recs.append("Written answers: answer the question that was asked first, then add detail.")
        if (written["completeness"] or 0) < 6:
            recs.append("Written answers: cover the key points and finish with a short real example (for behavioural questions use STAR).")
        if (written["communication"] or 0) < 6:
            recs.append("Written answers: use short, clear sentences in a logical order (point, explanation, example).")
    if unanswered and answered:
        recs.append(f"{unanswered} question(s) were left unanswered and earned no marks. Finish every question next time.")
    if not recs:
        recs.append("Every answered topic is strong. Try a higher difficulty level or a different role.")

    if written:
        mcq_correct = sum(1 for r in mcq_rows if r["answered"] and r["correct"])
        summary = (f"You earned {points:g} of {total} marks ({pct:g}%): {mcq_correct} of {len(mcq_rows)} multiple-choice questions correct"
                   + (f" and written answers averaging {written['avg_score']:g}/10. " if written["answered"] else " and no written answer submitted. ") + message)
    else:
        summary = f"You answered {correct} of {total} questions correctly ({pct:g}%). {message}"

    return {
        "total_questions": total, "answered": answered, "correct": correct, "incorrect": incorrect, "unanswered": unanswered,
        "points": round(points, 2), "percentage": pct, "score": pct, "avg_score": round(pct / 10, 1),
        "marks_per_question": round(100 / total, 1) if total else 0,
        "mcq_total": len(mcq_rows), "written": written,
        "level": level,
        "summary": summary,
        "topics": topics, "strongest": strongest, "weakest": weakest, "not_attempted": not_attempted, "revise": revise,
        "per_question": [{"position": r["position"], "topic": r.get("topic") or "General", "kind": r.get("kind", "mcq"),
                          "correct": (bool(r["correct"]) if r["answered"] else None),
                          "score": (r.get("score") if r.get("kind") == "written" and r["answered"] else None)} for r in rows],
        "recommendations": recs,
    }
