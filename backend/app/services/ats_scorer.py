"""Explainable ATS-compatibility scoring (Module 2).

This is an ESTIMATE based on keyword overlap, TF-IDF cosine similarity, section
completeness and formatting checks. It is not the result of any real company's ATS.

overall = w1*keyword + w2*sections + w3*formatting + w4*skills_experience
(each category is first normalised to 0-100, weights come from config.ATS_WEIGHTS)
"""
from collections import Counter

from .resume_parser import experience_indicators
from .skill_analyzer import SKILLS, count_skill_mentions, infer_best_role, skills_for_role
from .skills_data import IMPLIES, SOFT
from .text_utils import GENERIC_JD_WORDS, content_words, stem

DEFAULT_WEIGHTS = {"keyword_coverage": 0.40, "section_completeness": 0.25, "formatting": 0.15, "skills_experience": 0.20}

SECTION_POINTS = [  # (key, label, points)
    ("contact", "Contact details (email)", 20),
    ("education", "Education", 20),
    ("skills", "Skills", 20),
    ("experience", "Experience / internships", 20),
    ("projects", "Projects", 15),
    ("summary", "Summary / objective", 5),
]


def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))


def tfidf_cosine(resume_text, jd_text):
    """TF-IDF cosine similarity (0-1) between the resume and the job description."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        matrix = vec.fit_transform([resume_text or "", jd_text or ""])
        return float(cosine_similarity(matrix[0], matrix[1])[0][0])
    except ValueError:  # empty vocabulary
        return 0.0


def extract_jd_keywords(jd_text, max_terms=15):
    """Keywords of a job description = recognised skills + its most frequent meaningful terms."""
    skills = count_skill_mentions(jd_text)
    skill_tokens = set()
    for name in skills:
        skill_tokens.update(name.lower().replace("/", " ").split())
        skill_tokens.update(a for a in SKILLS[name]["aliases"])
    counts = Counter(w for w in content_words(jd_text, drop_generic=True)
                     if w not in skill_tokens and not w.isdigit() and len(w) > 3 and "." not in w)
    terms = [w for w, c in counts.most_common(40) if c >= 2][:max_terms]
    return sorted(skills), terms


def keyword_coverage(resume_text, jd_text):
    resume_skills = set(count_skill_mentions(resume_text))
    for s in list(resume_skills):
        resume_skills.update(IMPLIES.get(s, []))
    resume_stems = {stem(w) for w in content_words(resume_text)}
    jd_skills, jd_terms = extract_jd_keywords(jd_text)

    matched = [s for s in jd_skills if s in resume_skills] + [t for t in jd_terms if stem(t) in resume_stems]
    missing = [s for s in jd_skills if s not in resume_skills] + [t for t in jd_terms if stem(t) not in resume_stems]
    total = len(jd_skills) + len(jd_terms)
    coverage = (len(matched) / total * 100) if total else 0.0
    skill_cov = (len([s for s in jd_skills if s in resume_skills]) / len(jd_skills) * 100) if jd_skills else None
    return {"matched": matched, "missing": missing, "coverage": coverage, "total": total,
            "skill_coverage": skill_cov, "jd_skills": jd_skills}


def section_score(analysis):
    """analysis: dict from resume_parser.analyze_resume."""
    sections = analysis.get("sections", {})
    has = {
        "contact": bool(analysis.get("email")),
        "education": "education" in sections,
        "skills": "skills" in sections or bool(analysis.get("skills")),
        "experience": "experience" in sections,
        "projects": "projects" in sections,
        "summary": "summary" in sections,
    }
    earned = sum(p for k, _l, p in SECTION_POINTS if has[k])
    missing = [label for k, label, _p in SECTION_POINTS if not has[k]]
    return clamp(earned), missing


def formatting_score(analysis):
    checks = analysis.get("format_checks", [])
    total = sum(c["max"] for c in checks) or 1
    return clamp(sum(c["points"] for c in checks) / total * 100), [c for c in checks if not c["passed"]]


def experience_score(resume_text, kw):
    """70% required-skill coverage + 30% experience indicators (action verbs, numbers, years)."""
    ind = experience_indicators(resume_text)
    parts = 0
    if ind["bullets"]:
        parts += 35 * (ind["action_verb_bullets"] / ind["bullets"])
        parts += 35 * min(1.0, ind["quantified_bullets"] / max(1, ind["bullets"] * 0.4))
    parts += 15 if ind["has_experience_or_internship"] else 0
    parts += 15 if ind["has_projects"] or ind["mentions_years"] else 0
    indicators = clamp(parts)
    base = kw["skill_coverage"] if kw["skill_coverage"] is not None else kw["coverage"]
    return clamp(0.7 * base + 0.3 * indicators), indicators


def score_resume(resume_text, analysis, jd_text, weights=None, job_title=""):
    """Return the full explainable ATS evaluation as a dict.

    When `jd_text` is empty, computes a resume-only ATS estimate using the resume's own
    structure, formatting, experience indicators, detected skills, and (if available)
    the benchmark skill set for the given or inferred target role.
    """
    weights = weights or DEFAULT_WEIGHTS
    jd_clean = (jd_text or "").strip()
    sect, missing_sections = section_score(analysis)
    fmt, failed_checks = formatting_score(analysis)

    if jd_clean:
        kw = keyword_coverage(resume_text, jd_clean)
        cos = tfidf_cosine(resume_text, jd_clean)
        # keyword category: 70% keyword coverage + 30% TF-IDF similarity (cosine 0.4 already means a strong match)
        keyword_cat = clamp(0.7 * kw["coverage"] + 0.3 * clamp(cos * 250))
        skills_exp, indicators = experience_score(resume_text, kw)
        matched_keywords = kw["matched"]
        missing_keywords = kw["missing"]
        keyword_total = kw["total"]
        explanation = [
            f"Keyword coverage {keyword_cat:.0f}/100: {len(kw['matched'])} of {kw['total']} job keywords were found in your resume "
            f"and the TF-IDF similarity to the job description is {cos:.2f}.",
            f"Section completeness {sect:.0f}/100" + (f": missing {', '.join(missing_sections)}." if missing_sections else ": all key sections are present."),
            f"Formatting {fmt:.0f}/100" + (f": {len(failed_checks)} parsing/format check(s) failed." if failed_checks else ": all checks passed."),
            f"Skills & experience {skills_exp:.0f}/100: based on required-skill coverage and how many bullets start with action verbs or contain numbers.",
            "Weights used: " + ", ".join(f"{k.replace('_', ' ')} {int(v * 100)}%" for k, v in weights.items()) + ".",
            "This is an estimate for practice. It does not represent the result of any specific company's ATS.",
        ]
        if kw["total"] == 0:
            explanation.insert(0, "No clear keywords could be extracted from the job description, so keyword scores are low. Paste a fuller description.")
    else:
        raw_resume_skills = set(count_skill_mentions(resume_text))
        resume_skills = set(raw_resume_skills)
        for s in list(resume_skills):
            resume_skills.update(IMPLIES.get(s, []))

        benchmark = skills_for_role(job_title)
        if benchmark:
            role_label = (job_title or "").strip()
        else:
            inferred_role, inferred_skills = infer_best_role(resume_skills)
            benchmark = inferred_skills
            role_label = (job_title or "").strip() or inferred_role or ""

        cos = 0.0
        ind = experience_indicators(resume_text)
        parts = 0
        if ind["bullets"]:
            parts += 35 * (ind["action_verb_bullets"] / ind["bullets"])
            parts += 35 * min(1.0, ind["quantified_bullets"] / max(1, ind["bullets"] * 0.4))
        parts += 15 if ind["has_experience_or_internship"] else 0
        parts += 15 if ind["has_projects"] or ind["mentions_years"] else 0
        indicators = clamp(parts)

        if benchmark:
            bench_matched = [s for s in benchmark if s in resume_skills]
            missing_keywords = [s for s in benchmark if s not in resume_skills]
            extra_skills = sorted(s for s in raw_resume_skills if s not in bench_matched)
            matched_keywords = bench_matched + extra_skills
            benchmark_cov = len(bench_matched) / len(benchmark) * 100
            skill_richness = min(100.0, len(raw_resume_skills) * 12.5)
            keyword_cat = clamp(0.6 * benchmark_cov + 0.4 * skill_richness)
            skills_exp = clamp(0.5 * benchmark_cov + 0.5 * indicators)
            keyword_total = len(benchmark)
            kw_line = (
                f"Keyword coverage {keyword_cat:.0f}/100: resume-only check found {len(raw_resume_skills)} skill(s) on your "
                f"resume, matching {len(bench_matched)} of {len(benchmark)} core skills for the {role_label} profile. "
                "TF-IDF similarity is skipped because no job description was provided."
            )
        else:
            matched_keywords = sorted(raw_resume_skills)
            missing_keywords = []
            keyword_total = 0
            keyword_cat = 0.0
            skills_exp = indicators
            kw_line = (
                "Keyword coverage 0/100: no job description was provided and no recognisable technical skills "
                "were detected on your resume yet. Add a Skills section or enter a target role/job description."
            )

        explanation = [
            "Resume-only ATS estimate: scored from your current resume because no job description was provided.",
            kw_line,
            f"Section completeness {sect:.0f}/100" + (f": missing {', '.join(missing_sections)}." if missing_sections else ": all key sections are present."),
            f"Formatting {fmt:.0f}/100" + (f": {len(failed_checks)} parsing/format check(s) failed." if failed_checks else ": all checks passed."),
            f"Skills & experience {skills_exp:.0f}/100: based on your resume's skills, action verbs, quantified bullets, and experience/project sections.",
            "Weights used: " + ", ".join(f"{k.replace('_', ' ')} {int(v * 100)}%" for k, v in weights.items()) + ".",
            "This is an estimate for practice. It does not represent the result of any specific company's ATS.",
        ]

    categories = {"keyword_coverage": keyword_cat, "section_completeness": sect,
                  "formatting": fmt, "skills_experience": skills_exp}
    overall = clamp(sum(categories[k] * weights[k] for k in categories))

    return {
        "overall": round(overall, 1),
        "categories": {k: round(v, 1) for k, v in categories.items()},
        "cosine": round(cos, 4),
        "matched_keywords": matched_keywords,
        "missing_keywords": missing_keywords,
        "keyword_total": keyword_total,
        "missing_sections": missing_sections,
        "failed_checks": failed_checks,
        "indicators": round(indicators, 1),
        "explanation": explanation,
        "weights": weights,
    }


def score_label(score):
    if score >= 75:
        return "Strong match"
    if score >= 50:
        return "Moderate match"
    return "Needs work"
