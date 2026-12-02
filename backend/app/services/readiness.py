"""Transparent preparation indicator built from available SmartPrep assessments.

This is a coaching summary, not an employment or hiring probability.
"""

METHOD_VERSION = "readiness-v1"
WEIGHTS = {"ats": 0.40, "interview": 0.40, "skills": 0.20}


def calculate_readiness(ats_score=None, interview_score_10=None, skill_coverage=None):
    """Return a weighted mean of present signals; missing assessments are excluded, never treated as zero.

    The indicator is shown only when at least two independent components are available.
    """
    values = {
        "ats": ats_score,
        "interview": float(interview_score_10) * 10 if interview_score_10 is not None else None,
        "skills": skill_coverage,
    }
    components = []
    for key, value in values.items():
        if value is None:
            continue
        try:
            score = float(value)
        except (TypeError, ValueError):
            continue
        if not 0 <= score <= 100:
            continue
        components.append({"key": key, "score": round(score, 1), "weight": WEIGHTS[key]})

    if len(components) < 2:
        return {"score": None, "components": components, "version": METHOD_VERSION,
                "message": "Complete at least two assessments to see this supplementary preparation indicator."}

    weight_total = sum(item["weight"] for item in components)
    score = sum(item["score"] * item["weight"] for item in components) / weight_total
    return {"score": round(score), "components": components, "version": METHOD_VERSION,
            "message": "A weighted summary of completed assessments. It is not a probability of employment."}
