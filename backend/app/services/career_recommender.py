"""Career & learning recommendations (Module 5).

Built from the user's REAL results: missing skills, ATS analysis, interview weaknesses and goals.
Different inputs produce different recommendations. No guarantee of jobs or ATS scores is made.
"""
from .resources import get_certification, get_resource, project_idea_for_role
from .skill_analyzer import SKILLS, count_skill_mentions

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}
CATEGORY_LABELS = {
    "skill": "Skills to learn", "practice": "Technical practice", "project": "Project ideas",
    "certification": "Certification areas", "interview": "Interview preparation", "next_step": "Next steps",
}


def _rec(key, category, title, detail, priority, reason, resource_topic=None, resource=None):
    title_url = resource if resource else (get_resource(resource_topic) if resource_topic else (None, None))
    return {"source_key": key, "category": category, "title": title, "detail": detail, "priority": priority,
            "reason": reason, "resource_title": title_url[0], "resource_url": title_url[1]}


def build_recommendations(profile):
    """profile keys: role, resume_skills, missing (list of dicts), related (list of dicts), ats (dict|None),
    interview (dict|None), goals (str)."""
    role = profile.get("role") or "your target role"
    owned = set(profile.get("resume_skills") or [])
    missing = profile.get("missing") or []
    related = profile.get("related") or []
    ats = profile.get("ats")
    interview = profile.get("interview")
    goals = profile.get("goals") or ""
    recs = []

    # 1) skills to learn + practice (from the skill gap)
    for m in missing[:8]:
        skill = m["skill"]
        recs.append(_rec(f"skill:{skill.lower()}", "skill", f"Learn {skill}", m.get("learning_topic") or f"Study the fundamentals of {skill}.",
                         m.get("priority") or "Medium",
                         m.get("reason") or f"{skill} is required by the job description and was not found in your resume.", skill))
    for m in missing[:4]:
        if m.get("practice_idea"):
            recs.append(_rec(f"practice:{m['skill'].lower()}", "practice", f"Practise {m['skill']}", m["practice_idea"],
                             "High" if m.get("priority") == "High" else "Medium",
                             f"Hands-on practice turns knowledge of {m['skill']} into something you can demonstrate.", m["skill"]))
    for m in related[:3]:
        recs.append(_rec(f"skill:{m['skill'].lower()}", "skill", f"Bridge to {m['skill']}", m.get("learning_topic") or f"Learn the basics of {m['skill']}.",
                         "Medium" if m.get("priority") == "High" else "Low",
                         f"You already know {m.get('related_to')}, so {m['skill']} should be quicker to learn.", m["skill"]))

    # 2) skills named in the user's own career goals
    for skill in count_skill_mentions(goals):
        if skill not in owned and skill not in {m["skill"] for m in missing}:
            info = SKILLS[skill]
            recs.append(_rec(f"goal:{skill.lower()}", "skill", f"Learn {skill} (your career goal)", info["learn"], "Medium",
                             "You mentioned this in your career goals.", skill))

    # 3) project ideas
    top_missing = [m["skill"] for m in missing[:3]]
    if top_missing:
        recs.append(_rec("project:gap", "project", f"Build a project using {', '.join(top_missing)}",
                         f"Combine {', '.join(top_missing)} in one small project, publish it on GitHub and add it to your resume only after it works.",
                         "High", "A project is the best proof of a skill you are currently missing."))
    recs.append(_rec("project:role", "project", f"Role project for {role}", project_idea_for_role(role), "Medium",
                     "Projects aligned with the role strengthen both your resume and your interview answers."))

    # 4) ATS-related next steps
    if ats:
        score = ats.get("overall", 0)
        if score < 50:
            recs.append(_rec("resume:keywords", "next_step", "Align your resume with the job description",
                             "Rewrite your summary and project bullets so the real skills you have use the same terms as the job description.",
                             "High", f"Your estimated ATS compatibility is {score:.0f}/100."))
        elif score < 75:
            recs.append(_rec("resume:keywords", "next_step", "Fine-tune your resume keywords",
                             "Add missing keywords only where you genuinely have the skill, and quantify your achievements.", "Medium",
                             f"Your estimated ATS compatibility is {score:.0f}/100."))
        if ats.get("missing_sections"):
            recs.append(_rec("resume:sections", "next_step", "Complete missing resume sections",
                             "Add: " + ", ".join(ats["missing_sections"]) + ".", "Medium", "ATS software and recruiters look for standard sections."))

    # 5) interview preparation
    if interview and interview.get("sessions"):
        for w in (interview.get("weak_topics") or [])[:5]:
            pr = "High" if w["avg"] < 5 else "Medium" if w["avg"] < 7 else "Low"
            concepts = ", ".join(w.get("missing", [])[:4])
            recs.append(_rec(f"interview:{w['topic'].lower()}", "interview", f"Revise {w['topic']}",
                             f"Your average on {w['topic']} questions is {w['avg']}/10." + (f" Concepts to review: {concepts}." if concepts else ""),
                             pr, "This topic scored below your target in your mock interviews.", w["topic"]))
        if interview.get("avg", 10) < 7:
            recs.append(_rec("interview:practice", "interview", "Practise answering aloud with a clear structure",
                             "Use definition -> how it works -> example for technical answers and STAR for behavioural answers.", "Medium",
                             f"Your overall mock-interview average is {interview['avg']}/10.", resource=get_resource("Interview")))
    else:
        recs.append(_rec("next:take_interview", "interview", "Take a mock interview", "Complete at least one mock interview so recommendations can use your answer feedback.",
                         "Medium", "No completed interview results were found yet.", resource=get_resource("Interview")))

    # 6) certification areas
    seen_cert = 0
    for skill in list(top_missing) + list(owned) + list(SKILLS):
        cert = get_certification(skill)
        if cert and (skill in top_missing or skill in owned) and seen_cert < 2:
            recs.append(_rec(f"cert:{skill.lower()}", "certification", f"Certification area: {cert[0]}",
                             "Optional. Check the provider's page for the current syllabus, cost and availability.", "Low",
                             f"Relevant to {skill}, which appears in your skills or skill gap.", resource=cert))
            seen_cert += 1

    # 7) final step
    recs.append(_rec("next:reevaluate", "next_step", "Re-evaluate your resume and retake a mock interview",
                     "After completing the steps above, upload your updated resume, run the analysis again and compare scores.", "Medium",
                     "Comparing results over time shows whether your preparation is working."))

    seen, unique = set(), []
    for r in recs:
        if r["source_key"] not in seen:
            seen.add(r["source_key"])
            unique.append(r)
    unique.sort(key=lambda r: PRIORITY_ORDER[r["priority"]])
    return unique


def build_roadmap(recs):
    """Group recommendations into the 5-step learning roadmap shown on the page."""
    def pick(*cats):
        return [r for r in recs if r["category"] in cats]
    return [
        {"step": 1, "title": "Learn the missing fundamentals", "items": pick("skill")},
        {"step": 2, "title": "Complete practical exercises", "items": pick("practice")},
        {"step": 3, "title": "Build a small project", "items": pick("project")},
        {"step": 4, "title": "Practise related interview questions", "items": pick("interview")},
        {"step": 5, "title": "Re-evaluate resume and interview performance", "items": [r for r in recs if r["category"] in ("next_step", "certification")]},
    ]
