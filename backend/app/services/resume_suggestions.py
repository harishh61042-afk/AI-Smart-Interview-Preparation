"""Template-based resume improvement suggestions (local mode).

Nothing here invents experience, metrics or certifications. Rewrites contain
placeholders like [add a real metric] that the candidate must fill in honestly.
"""
import re

from .resume_parser import ACTION_VERBS, extract_bullets
from .text_utils import split_sentences

WEAK_STARTS = [
    (r"^responsible for\s+", "Led"), (r"^worked on\s+", "Built"), (r"^helped (?:with|to)?\s*", "Supported"),
    (r"^involved in\s+", "Contributed to"), (r"^assisted (?:in|with)?\s*", "Supported"), (r"^did\s+", "Completed"),
    (r"^was part of\s+", "Contributed to"), (r"^handled\s+", "Managed"), (r"^tasked with\s+", "Delivered"),
]


def _add(out, category, title, detail, original=None, suggested=None):
    out.append({"category": category, "title": title, "detail": detail, "original_text": original,
                "suggested_text": suggested, "is_ai": False})


def rewrite_weak_bullet(bullet):
    """Return an improved version of a weak bullet, or None when the bullet is fine."""
    low = bullet.lower()
    for pattern, verb in WEAK_STARTS:
        if re.match(pattern, low):
            rest = re.sub(pattern, "", bullet, flags=re.I).strip().rstrip(".")
            return f"{verb} {rest[0].lower() + rest[1:] if rest else ''} [add a real, measurable result if you have one]"
    return None


def generate_suggestions(resume_text, analysis, ats, jd_text=""):
    """analysis = resume_parser.analyze_resume dict, ats = ats_scorer.score_resume dict."""
    out = []
    # 1. missing sections
    for label in ats["missing_sections"]:
        _add(out, "sections", f"Add the '{label}' section",
             f"Your resume has no clearly labelled '{label}' section. ATS software and recruiters look for standard headings.")

    # 2. missing keywords (only real skills should be added)
    missing = ats["missing_keywords"][:10]
    if missing:
        if jd_text:
            _add(out, "keywords", "Missing keywords from the job description",
                 "These terms appear in the job description but not in your resume: " + ", ".join(missing) + ". "
                 "Add a keyword ONLY if you genuinely have that skill or experience - otherwise treat it as something to learn.")
        else:
            _add(out, "keywords", "Recommended keywords for your role profile",
                 "These skills are commonly expected for your inferred or target role profile but were not found in your resume: "
                 + ", ".join(missing) + ". "
                 "Add a keyword ONLY if you genuinely have that skill or experience - otherwise treat it as something to learn.")

    # 3. weak bullets -> improved bullets
    bullets = extract_bullets(resume_text)
    shown = 0
    for b in bullets:
        better = rewrite_weak_bullet(b)
        if better and shown < 5:
            _add(out, "bullets", "Replace a weak opening phrase",
                 "Start bullets with a strong action verb. Verify the rewrite is accurate before using it.", b, better)
            shown += 1
    unclear = [b for b in bullets if len(b.split()) < 6]
    for b in unclear[:2]:
        _add(out, "bullets", "Bullet point is very short",
             "Explain what you did, which tools you used and what the outcome was.", b,
             f"{b.rstrip('.')} using [tool/technology], resulting in [outcome you can verify]")

    # 4. measurable achievements
    if bullets:
        quantified = sum(1 for b in bullets if re.search(r"\d", b))
        if quantified / len(bullets) < 0.3:
            _add(out, "metrics", "Add measurable achievements",
                 f"Only {quantified} of {len(bullets)} bullets contain numbers. Where it is true, add figures such as users, "
                 "dataset size, response-time improvement or team size. Never invent numbers.")
        no_verb = [b for b in bullets if b.split()[0].lower().rstrip(",") not in ACTION_VERBS]
        if len(no_verb) > len(bullets) / 2:
            _add(out, "bullets", "Start bullets with action verbs",
                 "Most bullets do not begin with an action verb (e.g. Developed, Designed, Implemented, Optimised).")
    else:
        _add(out, "bullets", "Use bullet points",
             "Your experience and projects are not written as bullet points, which makes them harder to scan and parse.")

    # 5. project descriptions
    projects_block = analysis.get("sections", {}).get("projects", "")
    if projects_block:
        words = len(projects_block.split())
        count = max(1, len(analysis.get("projects", [])))
        if words / count < 25:
            _add(out, "projects", "Explain your projects in more detail",
                 "Each project should state the problem, the technologies used, your role and the result. "
                 "Example structure: 'Built <what> using <tech> to solve <problem>; <result>.'")
    else:
        _add(out, "projects", "Add a projects section",
             "Projects are important for freshers. Describe 2-3 projects with the technologies you used and your role.")

    # 6. grammar / readability
    long_sentences = [s for s in split_sentences(resume_text) if len(s.split()) > 35]
    if long_sentences:
        _add(out, "readability", "Shorten very long sentences",
             f"{len(long_sentences)} sentence(s) exceed 35 words. Split them so they are easy to scan.", long_sentences[0][:200], None)
    if re.search(r"\b(I|my|me)\b", resume_text) and len(re.findall(r"\b(I|my|me)\b", resume_text)) >= 3:
        _add(out, "readability", "Avoid first-person pronouns",
             "Resumes usually omit 'I' and 'my'. Write 'Developed a Flask app' instead of 'I developed my Flask app'.")

    # 7. formatting
    for check in ats["failed_checks"]:
        _add(out, "formatting", check["label"] + " - needs attention", check["tip"] or "")

    # 8. job-description alignment
    if ats["cosine"] < 0.12 and jd_text:
        _add(out, "alignment", "Align wording with the job description",
             "Your resume uses quite different wording from the job description. Mirror its important terms where they honestly "
             "describe your work, and tailor your summary and top projects to the role.")
    return out


def ai_rewrite_suggestions(resume_text, jd_text, job_title):
    """AI mode: improved wording for up to 4 bullets. Returns a list of suggestion dicts (is_ai=True).
    Raises ai_provider.AIError when the provider fails - callers keep the local suggestions."""
    from . import ai_provider
    bullets = sorted(extract_bullets(resume_text), key=lambda b: (bool(re.search(r"\d", b)), len(b)))[:4]
    if not bullets:
        return []
    prompt = (f"Target role: {job_title}\nJob description excerpt: {ai_provider.redact_personal_info(jd_text[:1200])}\n"
              "Rewrite each resume bullet to be clearer and stronger with a strong action verb. Do NOT invent tools, numbers, "
              "achievements or experience that are not in the original; use [add a real metric] where a number would help.\n"
              "Bullets:\n" + "\n".join(f"{i + 1}. {ai_provider.redact_personal_info(b)}" for i, b in enumerate(bullets)) +
              '\nReturn ONLY JSON: {"rewrites":[{"original":"...","improved":"..."}]}')
    data = ai_provider.generate_json("You are an expert resume coach. Reply with valid JSON only.", prompt)
    rows = data.get("rewrites") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ai_provider.AIError("AI rewrite response had an unexpected format.")
    out = []
    for row in rows[:4]:
        if isinstance(row, dict) and row.get("original") and row.get("improved"):
            out.append({"category": "bullets", "title": "AI-suggested rewrite (verify before using)",
                        "detail": "Generated by an AI model. Check that every detail is true before adding it to your resume.",
                        "original_text": str(row["original"])[:500], "suggested_text": str(row["improved"])[:500], "is_ai": True})
    return out
