"""Skill extraction, matching and skill-gap calculation (Module 3)."""
import re

from .skills_data import (
    CATEGORIES,
    IMPLIES,
    OPTIONAL_HINTS,
    RELATED_GROUPS,
    ROLE_SKILLS,
    SKILL_ROWS,
    SOFT,
    SOFT_REQUIRED_HINTS,
)

# name -> {category, aliases, learn, practice}
SKILLS = {
    row[0]: {"category": row[1], "aliases": row[2], "learn": row[3], "practice": row[4]}
    for row in SKILL_ROWS
}


def _compile(aliases):
    parts = [re.escape(a.lower()) for a in sorted(aliases, key=len, reverse=True)]
    # whole-word match: "java" must not match inside "javascript", "sql" not inside "mysql"
    return re.compile(r"(?<![a-z0-9+#.])(?:" + "|".join(parts) + r")(?![a-z0-9+#]|\.[a-z0-9])")


_PATTERNS = {name: _compile(set(info["aliases"]) | {name.lower()}) for name, info in SKILLS.items()}


def category_of(skill):
    return SKILLS[skill]["category"] if skill in SKILLS else "Other"


def count_skill_mentions(text):
    """{skill: number_of_mentions} for every dictionary skill found in `text`."""
    low = (text or "").lower()
    found = {}
    for name, pat in _PATTERNS.items():
        n = len(pat.findall(low))
        if n:
            found[name] = n
    return found


def extract_skills(text):
    """Skills grouped by category: {category: [skill, ...]} (empty groups removed)."""
    mentions = count_skill_mentions(text)
    grouped = {c: [] for c in CATEGORIES}
    for skill in sorted(mentions):
        grouped[category_of(skill)].append(skill)
    return {c: v for c, v in grouped.items() if v}


def flat_skills(grouped):
    return [s for skills in (grouped or {}).values() for s in skills]


def with_soft_skills(grouped, soft_skills):
    """Copy of `grouped` that also contains the candidate's soft skills.

    The resume parser stores soft skills separately, but a job description may ask for them,
    so they must count when the skill gap is calculated.
    """
    merged = {c: list(v) for c, v in (grouped or {}).items()}
    if soft_skills:
        merged[SOFT] = sorted(set(merged.get(SOFT, [])) | set(soft_skills))
    return merged


def related_skills(skill, owned):
    """Skills the candidate owns that belong to the same family as `skill`."""
    hits = set()
    for group in RELATED_GROUPS:
        if skill in group:
            hits |= (group & set(owned)) - {skill}
    return sorted(hits)


def job_skill_priorities(jd_text):
    """{skill: {mentions, priority, score}} for every skill named in a job description.

    score = mentions + 2 when a line says it is required, - 1 when it is optional
    High >= 3, Medium == 2, otherwise Low.
    """
    result = {}
    lines = [ln for ln in (jd_text or "").lower().split("\n") if ln.strip()] or [(jd_text or "").lower()]
    for name, pat in _PATTERNS.items():
        mentions, required, optional = 0, False, False
        for ln in lines:
            n = len(pat.findall(ln))
            if not n:
                continue
            mentions += n
            required = required or any(h in ln for h in SOFT_REQUIRED_HINTS)
            optional = optional or any(h in ln for h in OPTIONAL_HINTS)
        if not mentions:
            continue
        score = max(1, mentions + (2 if required else (-1 if optional else 0)))
        priority = "High" if score >= 3 else ("Medium" if score == 2 else "Low")
        result[name] = {"mentions": mentions, "priority": priority, "score": score}
    return result


def _expand_owned_skills(resume_skills_grouped):
    owned = set(flat_skills(resume_skills_grouped))
    for skill in list(owned):
        owned.update(IMPLIES.get(skill, []))  # e.g. MySQL implies SQL
    return owned


def infer_best_role(skills_input):
    """Infer the closest role from ROLE_SKILLS based on a skill dict or flat collection.

    Returns (title_cased_role, [benchmark_skills]) when at least one skill overlaps,
    otherwise (None, []).
    """
    if isinstance(skills_input, dict):
        owned = _expand_owned_skills(skills_input)
    else:
        owned = set(skills_input or [])
        for skill in list(owned):
            owned.update(IMPLIES.get(skill, []))
    if not owned:
        return None, []
    best_key, best_score = None, (0, 0.0)
    for role_key in sorted(ROLE_SKILLS):
        req = ROLE_SKILLS[role_key]
        hits = sum(1 for s in req if s in owned)
        if not hits:
            continue
        score = (hits, hits / len(req))
        if score > best_score:
            best_key, best_score = role_key, score
    if not best_key:
        return None, []
    return best_key.title(), list(ROLE_SKILLS[best_key])


def analyze_skill_gap(resume_skills_grouped, jd_text, job_title=""):
    """Compare resume skills with job-description skills (or inferred/role benchmark when JD is blank).

    Skill Coverage = matched required skills / distinct required skills x 100
    Skill Gap      = 100 - coverage
    "Related" skills (same family, e.g. MySQL vs PostgreSQL) are NOT counted as matched.
    """
    owned = _expand_owned_skills(resume_skills_grouped)
    jd_clean = (jd_text or "").strip()
    from_jd = bool(jd_clean)

    if from_jd:
        required = job_skill_priorities(jd_clean)
        role_label = (job_title or "").strip()
    else:
        benchmark = skills_for_role(job_title)
        if benchmark:
            role_label = (job_title or "").strip()
        else:
            inferred_role, inferred_skills = infer_best_role(owned)
            benchmark = inferred_skills
            role_label = (job_title or "").strip() or inferred_role or ""
        required = {
            skill: {
                "mentions": 1,
                "priority": "High" if idx < 3 else ("Medium" if idx < 5 else "Low"),
                "score": max(1, len(benchmark) - idx),
            }
            for idx, skill in enumerate(benchmark)
        }

    items, matched, missing, related = [], [], [], []
    for skill, info in sorted(required.items(), key=lambda kv: (-kv[1]["score"], kv[0])):
        cat = category_of(skill)
        base = {"skill": skill, "category": cat, "mentions": info["mentions"]}
        if skill in owned:
            matched.append(skill)
            reason = ("Found in your resume and requested in the job description." if from_jd
                      else f"Found in your resume and expected for the {role_label or 'target'} role profile.")
            items.append({**base, "status": "matched", "priority": None,
                          "reason": reason,
                          "learning_topic": None, "practice_idea": None, "related_to": None})
            continue
        rel = related_skills(skill, owned)
        info_row = SKILLS.get(skill, {})
        if from_jd:
            reason = f"'{skill}' is mentioned {info['mentions']} time(s) in the job description" + (
                f" for the {role_label} role." if role_label else ".")
        else:
            reason = (f"'{skill}' is a typical skill for the {role_label} role "
                      "(inferred from your resume / target role since no job description was provided).")
        if not rel:
            missing.append(skill)
            items.append({**base, "status": "missing", "priority": info["priority"], "reason": reason,
                          "learning_topic": info_row.get("learn"), "practice_idea": info_row.get("practice"),
                          "related_to": None})
            continue
        related.append(skill)
        items.append({**base, "status": "related", "priority": info["priority"],
                      "reason": reason + f" You have related skill(s): {', '.join(rel)}.",
                      "learning_topic": info_row.get("learn"), "practice_idea": info_row.get("practice"),
                      "related_to": ", ".join(rel)})

    total = len(required)
    if total == 0:
        msg = (
            "No recognisable skills were found in this job description. Add a fuller "
            "description that names technologies and tools (for example Python, SQL, React) "
            "to get a skill-gap analysis."
            if from_jd else
            "No recognisable technical skills were detected in your resume yet, and no target role "
            "matched a built-in skill profile. Add technical skills to your resume or enter a target "
            "job title / description for a detailed skill-gap analysis."
        )
        return {"items": [], "required_count": 0, "matched_count": 0, "coverage_pct": None, "gap_pct": None,
                "message": msg, "matched": [], "missing": [], "related": []}
    coverage = round(len(matched) / total * 100, 1)
    return {"items": items, "required_count": total, "matched_count": len(matched),
            "coverage_pct": coverage, "gap_pct": round(100 - coverage, 1), "message": None,
            "matched": matched, "missing": missing, "related": related}


def skills_for_role(role):
    """Typical skills for a role title (substring match against ROLE_SKILLS keys)."""
    role = (role or "").lower()
    for key, skills in ROLE_SKILLS.items():
        if key in role or (role in key and len(role) > 3):
            return skills
    return []


def soft_skill_names():
    return [n for n, i in SKILLS.items() if i["category"] == SOFT]
