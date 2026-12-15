"""Interview answer evaluation (Module 4).

Rubric (config.RUBRIC_WEIGHTS): relevance 25%, correctness 30%, completeness 20%, clarity 15%, examples 10%.
HR/behavioral/project questions use config.RUBRIC_WEIGHTS_SOFT (no single "correct" answer).
The local evaluator is an APPROXIMATION based on concept/keyword matching - not a human judgement.
"""
import logging
import re
from collections import Counter, defaultdict

from . import ai_provider
from .text_utils import content_stems, split_sentences

log = logging.getLogger(__name__)

DEFAULT_WEIGHTS = {"relevance": 0.25, "correctness": 0.30, "completeness": 0.20, "clarity": 0.15, "examples": 0.10}
SOFT_WEIGHTS = {"relevance": 0.30, "correctness": 0.10, "completeness": 0.20, "clarity": 0.20, "examples": 0.20}
TARGET_WORDS = {"beginner": 40, "intermediate": 70, "advanced": 100}
EXAMPLE_MARKERS = ["for example", "for instance", "e.g", "such as", "in my project", "in my previous", "i built", "i developed",
                   "i used", "i worked", "when i", "in one of my", "during my", "my project", "i implemented", "i created"]
RUBRIC_KEYS = ("relevance", "correctness", "completeness", "clarity", "examples")


def _clamp10(v):
    return max(0.0, min(10.0, v))


def is_soft(qtype):
    return qtype in ("hr", "behavioral", "project")


def concept_name(concept):
    return concept.split("|")[0].strip()


def concept_matched(concept, answer_low, answer_stems):
    for alt in (a.strip().lower() for a in concept.split("|")):
        if not alt:
            continue
        if len(alt) <= 4:
            if re.search(r"(?<![a-z0-9])" + re.escape(alt) + r"(?![a-z0-9])", answer_low):
                return True
        elif alt in answer_low:
            return True
        else:
            stems = set(content_stems(alt))
            if stems and stems <= answer_stems:
                return True
    return False


def concept_coverage(concepts, answer):
    low = (answer or "").lower()
    stems = set(content_stems(answer))
    matched = [c for c in concepts if concept_matched(c, low, stems)]
    missing = [c for c in concepts if c not in matched]
    return matched, missing


def _relevance(question, answer, concepts_cov, soft):
    q_stems = set(content_stems(question["text"]))
    a_stems = set(content_stems(answer))
    overlap = len(q_stems & a_stems) / len(q_stems) if q_stems else 0.0
    if soft:
        return _clamp10(10 * min(1.0, overlap * 1.5 * 0.5 + concepts_cov * 0.6))
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    reference = " ".join([question["text"], question.get("expected_answer") or "", " ".join(concept_name(c) for c in question.get("key_concepts", []))])
    try:
        m = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit_transform([answer, reference])
        cos = float(cosine_similarity(m[0], m[1])[0][0])
    except ValueError:
        cos = 0.0
    return _clamp10(0.6 * min(10, cos * 22) + 0.4 * 10 * min(1.0, overlap * 2.5))


def _clarity(answer):
    words = answer.split()
    sentences = split_sentences(answer)
    score = 10.0
    if len(words) < 8:
        score -= 5
    avg = len(words) / max(1, len(sentences))
    if avg > 30:
        score -= 2.5
    if avg < 4 and len(words) >= 8:
        score -= 2
    if len(words) >= 15 and len(sentences) == 1:
        score -= 2
    lowered = [w.lower() for w in words]
    if len(lowered) >= 10 and len(set(lowered)) / len(lowered) < 0.45:
        score -= 3
    if answer.isupper() and len(words) > 3:
        score -= 2
    return _clamp10(score)


def _examples(answer):
    low = answer.lower()
    markers = sum(1 for m in EXAMPLE_MARKERS if m in low)
    score = 2.0 if markers == 0 else 6.0 if markers == 1 else 9.0
    if re.search(r"\d", answer):
        score += 1.5
    if re.search(r"[`()_{}\[\]=]", answer) and markers == 0:
        score += 1.0  # code-like detail
    return _clamp10(score)


def evaluate_local(question, answer, weights=None, soft_weights=None):
    """question: dict with text, qtype, difficulty, topic, key_concepts, expected_answer, follow_up."""
    answer = (answer or "").strip()
    qtype = question.get("qtype", "technical")
    soft = is_soft(qtype)
    weights = (soft_weights or SOFT_WEIGHTS) if soft else (weights or DEFAULT_WEIGHTS)
    concepts = question.get("key_concepts") or []
    matched, missing = concept_coverage(concepts, answer)
    cov = len(matched) / len(concepts) if concepts else 0.0
    words = len(answer.split())
    target = 80 if soft else TARGET_WORDS.get(question.get("difficulty", "intermediate"), 70)
    length_score = _clamp10(10 * words / target)

    sub = {
        "relevance": _relevance(question, answer, cov, soft),
        "correctness": _clamp10(10 * cov) if concepts else _clamp10(length_score * 0.6),
        "completeness": _clamp10((0.7 * length_score + 3 * cov) if soft else (0.5 * length_score + 5 * cov)),
        "clarity": _clarity(answer),
        "examples": _examples(answer),
    }
    score = sum(sub[k] * weights[k] for k in RUBRIC_KEYS)
    if words < 4:
        score = min(score, 2.0)
    elif words < 10:
        score = min(score, 4.0)

    strengths, weaknesses, suggestions = [], [], []
    if sub["relevance"] >= 6.5:
        strengths.append("Your answer stays on topic and addresses the question.")
    if concepts and cov >= 0.6:
        strengths.append("You covered key ideas such as: " + ", ".join(concept_name(c) for c in matched[:4]) + ".")
    if sub["clarity"] >= 7.5 and words >= 15:
        strengths.append("The answer is clearly written and easy to follow.")
    if sub["examples"] >= 6:
        strengths.append("You supported your answer with an example or concrete detail.")
    if sub["relevance"] < 4:
        weaknesses.append("The answer drifts away from what the question asks.")
        suggestions.append("Restate the question in your own words first, then answer it directly.")
    if concepts and cov < 0.5:
        weaknesses.append("Several important concepts are missing from the answer.")
        suggestions.append("Revise the topic and make sure to mention its core terms and ideas.")
    if words < target * 0.5:
        weaknesses.append("The answer is brief and lacks depth.")
        suggestions.append(f"Aim for about {target} words: define the idea, explain how it works, then give an example.")
    if sub["examples"] < 5:
        weaknesses.append("There is no concrete example or real project detail.")
        suggestions.append("Add a short real example, e.g. 'In my project I used ... to ...'.")
    if sub["clarity"] < 6 and words >= 8:
        weaknesses.append("The answer is hard to follow (very long sentences or repetition).")
        suggestions.append("Use short sentences and a clear order: definition, how it works, example.")
    if soft:
        if cov < 0.75:
            suggestions.append("Structure the answer with STAR: Situation, Task, Action, Result.")
    if not strengths:
        strengths.append("You attempted the question - use the feedback below to strengthen it.")
    if not weaknesses:
        weaknesses.append("The approximate local rubric found no major weaknesses.")
    if not suggestions:
        suggestions.append("Good answer. Practise delivering it in about a minute and be ready for a follow-up question.")

    missing_names = [concept_name(c) for c in missing]
    revise = [question.get("topic")] if question.get("topic") else []
    revise += missing_names[:3]
    follow = [question["follow_up"]] if question.get("follow_up") else []
    return {
        "score": round(score, 1), **{k: round(v, 1) for k, v in sub.items()},
        "strengths": strengths, "weaknesses": weaknesses, "missing_concepts": missing_names,
        "suggestions": suggestions, "sample_answer": question.get("expected_answer") or "",
        "topics_to_revise": revise, "follow_ups": follow, "mode": "local",
    }


def _ai_prompt(question, answer, weights):
    concepts = ", ".join(concept_name(c) for c in question.get("key_concepts", [])) or "none"
    return (
        f"Question ({question.get('qtype')}, {question.get('difficulty')}): {question['text']}\n"
        f"Key concepts a good answer may cover: {concepts}\n"
        f"Reference answer (may be empty): {(question.get('expected_answer') or '')[:800]}\n"
        f"Candidate answer: {ai_provider.redact_personal_info(answer)[:3000]}\n\n"
        "Score the candidate answer from 0 to 10 for each rubric item: "
        + ", ".join(f"{k} ({int(v * 100)}%)" for k, v in weights.items()) + ". "
        "For HR/behavioral questions judge structure (STAR), clarity and examples, not one exact answer. Be fair and specific. "
        'Return ONLY JSON: {"score":0-10,"relevance":0-10,"correctness":0-10,"completeness":0-10,"clarity":0-10,"examples":0-10,'
        '"strengths":[...],"weaknesses":[...],"missing_concepts":[...],"suggestions":[...],"sample_answer":"...",'
        '"topics_to_revise":[...],"follow_ups":[...]}')


def evaluate_answer(question, answer, weights=None, soft_weights=None):
    """Return (evaluation dict, note). Uses AI when available, otherwise (or on failure) the local rubric."""
    note = None
    if ai_provider.is_ai_enabled():
        used = (soft_weights or SOFT_WEIGHTS) if is_soft(question.get("qtype")) else (weights or DEFAULT_WEIGHTS)
        try:
            raw = ai_provider.generate_json(
                "You are a fair, experienced interviewer who evaluates answers. Reply with valid JSON only.",
                _ai_prompt(question, answer, used))
            result = ai_provider.validate_ai_evaluation(raw)
            # keep the final score consistent with the configured rubric weights
            result["score"] = round(_clamp10(sum(result[k] * used[k] for k in RUBRIC_KEYS)), 1)
            result["mode"] = ai_provider.get_ai_status()["mode"]
            return result, None
        except ai_provider.AIError as exc:
            note = f"AI feedback was unavailable ({exc}). An approximate local evaluation was used instead."
            log.info("AI evaluation fallback: %s", exc)
    return evaluate_local(question, answer, weights, soft_weights), note


def build_interview_report(items, total_questions):
    """items: list of dicts {topic, qtype, evaluation: {score, relevance..., missing_concepts}} for ANSWERED questions."""
    answered = len(items)
    if not answered:
        return {"total_questions": total_questions, "answered": 0, "avg_score": 0.0, "percentage": 0.0, "strongest": [],
                "weakest": [], "frequent_missing": [], "rubric_avg": {}, "per_question": [], "recommendations":
                ["Answer at least one question to receive a report."]}
    avg = sum(i["evaluation"]["score"] for i in items) / answered
    topic_scores = defaultdict(list)
    for i in items:
        topic_scores[i["topic"] or "General"].append(i["evaluation"]["score"])
    topic_avg = {t: round(sum(v) / len(v), 1) for t, v in topic_scores.items()}
    ranked = sorted(topic_avg.items(), key=lambda kv: -kv[1])
    strongest = [{"topic": t, "avg": s} for t, s in ranked if s >= 7][:3]
    weakest = [{"topic": t, "avg": s} for t, s in sorted(topic_avg.items(), key=lambda kv: kv[1]) if s < 7][:3]
    missing = Counter(c for i in items for c in i["evaluation"].get("missing_concepts", []))
    rubric = {k: round(sum(i["evaluation"].get(k, 0) for i in items) / answered, 1) for k in RUBRIC_KEYS}

    recs = []
    for w in weakest:
        concepts = [c for i in items if (i["topic"] or "General") == w["topic"] for c in i["evaluation"].get("missing_concepts", [])]
        extra = f" Focus on: {', '.join(dict.fromkeys(concepts[:4]))}." if concepts else ""
        recs.append(f"Revise {w['topic']} (average {w['avg']}/10).{extra}")
    if rubric["examples"] < 5:
        recs.append("Add a concrete example or project detail to every answer.")
    if rubric["completeness"] < 5:
        recs.append("Give fuller answers: definition, how it works, example.")
    if rubric["clarity"] < 6:
        recs.append("Use shorter sentences and a clear structure.")
    if answered < total_questions:
        recs.append(f"You skipped {total_questions - answered} question(s). Attempt them to complete your practice.")
    if not recs:
        recs.append("Strong performance. Try a harder difficulty level or a different interview type.")
    return {"total_questions": total_questions, "answered": answered, "avg_score": round(avg, 1), "percentage": round(avg * 10, 1),
            "strongest": strongest, "weakest": weakest, "frequent_missing": [{"concept": c, "count": n} for c, n in missing.most_common(6)],
            "rubric_avg": rubric, "per_question": [{"topic": i["topic"], "score": i["evaluation"]["score"]} for i in items],
            "recommendations": recs}
