"""Interview question generation (Module 4).

Multiple-choice interviews (current)
    generate_questions()      -> (questions, mode, note); ALWAYS at least quiz.MIN_QUESTIONS questions or an empty list
    AI mode                   -> contextual 4-option questions from the configured provider (strictly validated)
    Local mode / fallback     -> rule-based selection from mcq_bank.py using role, resume skills, skill gaps,
                                 chosen topics and difficulty

Mixed interviews (current): MCQ + written answers
    answer_format "auto"    -> HR / behavioural interviews are about half written answers, mixed interviews ~30 %,
                               technical interviews ~20 %; "mcq" = multiple choice only; "written" = written answers only
    Written questions come from written_bank.py (AI evaluates the answers, see written_evaluator.py); every question
    dict has kind = "mcq" | "written".

Open-ended questions (legacy, only used to keep old interviews readable)
    generate_open_questions() / generate_local_questions()
"""
import logging
import math
import random
from collections import Counter

from . import ai_provider, mcq_bank, written_bank
from .question_bank import B, H, T, TOPIC_ALIASES
from .quiz import DEFAULT_QUESTIONS, MAX_QUESTIONS, MIN_QUESTIONS, OPTION_COUNT
from .skill_analyzer import skills_for_role

log = logging.getLogger(__name__)
LEVELS = {"beginner": 0, "intermediate": 1, "advanced": 2}


def _topic_skills(topic):
    return set(TOPIC_ALIASES.get(topic, [topic]))


def _relevance(q, selected, resume_skills, missing, role_skills, difficulty):
    skills = _topic_skills(q["topic"])
    score = 0.0
    if skills & selected:
        score += 6
    if skills & resume_skills:
        score += 3
    if skills & missing:
        score += 4  # practise the gaps found in the skill-gap analysis
    if skills & role_skills:
        score += 2
    if q["topic"] in ("OOP", "Data Structures", "Problem Solving", "SQL"):
        score += 1  # foundations are asked often
    gap = abs(LEVELS[q["difficulty"]] - LEVELS[difficulty])
    score += {0: 2, 1: 0.5}.get(gap, -1.5)
    return score


def _project_questions(project_titles):
    out = []
    for title in project_titles[:2]:
        out.append({"topic": "Resume project", "qtype": "project", "difficulty": "intermediate",
                    "text": f"In your project '{title}', which technologies did you use, and why did you choose them?",
                    "key_concepts": ["technolog|tools|stack|framework|language", "why|because|chose|reason|decided", "problem|purpose|goal|solve",
                                     "challenge|difficult|issue|bug", "result|outcome|users|learned|improved"],
                    "expected_answer": "Briefly state the problem the project solved, list the technologies and justify each choice, describe one challenge you faced and how you solved it, and state the outcome or what you learned.",
                    "follow_up": "What would you improve if you had another month?"})
    if project_titles:
        out.append({"topic": "Resume project", "qtype": "project", "difficulty": "advanced",
                    "text": f"What was the biggest technical challenge in '{project_titles[0]}', and how did you solve it?",
                    "key_concepts": ["challenge|problem|issue|bug", "solution|solved|fixed|approach", "debug|test|research|documentation", "result|outcome|learned"],
                    "expected_answer": "Describe a concrete technical problem, the steps you took to diagnose it, the solution you implemented and what you learned.",
                    "follow_up": "How would you prevent that problem in the future?"})
    return out


def _take(pool, n, rng, scorer=None):
    if scorer:
        scored = [(scorer(q) + rng.random() * 0.8, i, q) for i, q in enumerate(pool)]
        scored.sort(key=lambda t: -t[0])
        return [q for _s, _i, q in scored[:n]]
    items = list(pool)
    rng.shuffle(items)
    return items[:n]


def generate_local_questions(role, interview_type, difficulty, count, topics=(), resume_skills=(), missing_skills=(),
                             project_titles=(), seed=None):
    """Return up to `count` unique question dicts chosen by simple, transparent rules."""
    rng = random.Random(seed)
    selected = {s for t_ in topics for s in _topic_skills(t_.strip())} | {t_.strip() for t_ in topics}
    resume_set, missing_set = set(resume_skills), set(missing_skills)
    role_set = set(skills_for_role(role))

    def tech_scorer(q):
        return _relevance(q, selected, resume_set, missing_set, role_set, difficulty)

    def soft_scorer(q):
        gap = abs(LEVELS[q["difficulty"]] - LEVELS[difficulty])
        return {0: 2, 1: 1}.get(gap, 0)

    projects = _project_questions(list(project_titles))
    chosen = []
    if interview_type == "technical":
        chosen += projects[:min(2, max(0, count // 4))] if projects else []
        chosen += _take(T, count, rng, tech_scorer)
    elif interview_type == "hr":
        chosen += _take(H, count, rng, soft_scorer)
        chosen += _take(B, count, rng, soft_scorer)
    elif interview_type == "behavioral":
        chosen += projects[:1] if (projects and count > 4) else []
        chosen += _take(B, count, rng, soft_scorer)
        chosen += _take(H, count, rng, soft_scorer)
    else:  # mixed: roughly 50% technical, 25% behavioral, 25% HR
        n_beh = max(1, count // 4)
        n_hr = max(1, count // 4)
        n_tech = max(1, count - n_beh - n_hr)
        n_proj = min(len(projects), 1 if n_tech >= 3 else 0)
        chosen += projects[:n_proj]
        chosen += _take(T, n_tech - n_proj, rng, tech_scorer)
        chosen += _take(B, n_beh, rng, soft_scorer)
        chosen += _take(H, n_hr, rng, soft_scorer)
        # Technical first, then behavioural/HR - feels like a real interview
    unique, seen = [], set()
    for q in chosen:
        if q["text"] not in seen:
            seen.add(q["text"])
            unique.append(q)
    return unique[:count]


def _ai_prompt(role, interview_type, difficulty, count, topics, resume_skills, missing_skills, project_titles, jd_text):
    r = ai_provider.redact_personal_info
    return (
        f"Create {count} distinct mock-interview questions.\n"
        f"Role: {role}\nInterview type: {interview_type}\nDifficulty: {difficulty}\n"
        f"Topics to practise: {', '.join(topics) or 'none specified'}\n"
        f"Candidate skills: {', '.join(list(resume_skills)[:20]) or 'unknown'}\n"
        f"Skills the job wants that the candidate lacks: {', '.join(list(missing_skills)[:10]) or 'none'}\n"
        f"Candidate project names: {r(', '.join(project_titles[:4])) or 'none'}\n"
        f"Job description excerpt: {r((jd_text or '')[:1200])}\n\n"
        'Return ONLY JSON: {"questions":[{"text":"...","type":"technical|hr|behavioral|project","topic":"short topic",'
        '"key_concepts":["3-6 concepts a good answer should mention"],"expected_answer":"2-4 sentence model answer","follow_up":"one follow-up"}]}. '
        "For 'mixed' interviews include technical, behavioral and HR questions. Do not ask for personal data.")


def generate_open_questions(role, interview_type, difficulty, count, topics=(), resume_skills=(), missing_skills=(),
                            project_titles=(), jd_text=""):
    """LEGACY: open-ended (typed-answer) questions. Kept so old interviews stay readable; new interviews are multiple choice."""
    note = None
    if ai_provider.is_ai_enabled():
        try:
            data = ai_provider.generate_json(
                "You are an experienced technical interviewer. Reply with valid JSON only.",
                _ai_prompt(role, interview_type, difficulty, count, topics, resume_skills, missing_skills, project_titles, jd_text))
            questions = ai_provider.validate_ai_questions(data, count)
            for q in questions:
                q["difficulty"] = difficulty
            if len(questions) < count:  # top up from the local bank
                extra = generate_local_questions(role, interview_type, difficulty, count * 2, topics, resume_skills,
                                                 missing_skills, project_titles)
                have = {q["text"].lower() for q in questions}
                questions += [q for q in extra if q["text"].lower() not in have][:count - len(questions)]
            return questions[:count], ai_provider.get_ai_status()["mode"], None
        except ai_provider.AIError as exc:
            note = f"AI question generation was unavailable ({exc}) so the local question bank was used."
            log.info("Falling back to local questions: %s", exc)
    return generate_local_questions(role, interview_type, difficulty, count, topics, resume_skills, missing_skills,
                                    project_titles), "local", note


# ====================================================================== multiple choice
def clamp_count(count):
    """Number of questions to create: default 10, never below MIN_QUESTIONS, never above MAX_QUESTIONS."""
    try:
        count = int(count)
    except (TypeError, ValueError):
        count = DEFAULT_QUESTIONS
    return max(MIN_QUESTIONS, min(count, MAX_QUESTIONS))


def _with_shuffled_options(item, rng):
    options = [item["correct"]] + list(item["wrong"])
    rng.shuffle(options)
    return {"kind": "mcq", "text": item["text"], "qtype": item["qtype"], "difficulty": item["difficulty"], "topic": item["topic"],
            "options": options, "correct_index": options.index(item["correct"]), "explanation": item["explanation"]}


def _technical_score(q, difficulty, role_topics, selected, missing, resume):
    topic, score = q["topic"], 0.0
    if topic in selected:
        score += 6      # the candidate asked for it
    if topic in missing:
        score += 4      # a gap found by the skill-gap analysis
    if topic in role_topics:
        score += 5      # core topic of the role
    if topic in resume:
        score += 2      # something the candidate claims to know
    gap = abs(mcq_bank.LEVELS[q["difficulty"]] - mcq_bank.LEVELS[difficulty])
    return score + {0: 3.0, 1: 1.0}.get(gap, -1.0)


def _pick_technical(n, difficulty, role_topics, selected, missing, resume, rng, exclude=()):
    """n distinct technical questions, most relevant first, spread over several topics.

    Order of preference: topics of the role / chosen / missing / resume  ->  foundation topics. Questions that are
    unrelated to the role are never used just to reach the number.
    """
    if n <= 0:
        return []
    relevant = set(role_topics) | selected | missing | resume
    pools = [relevant, set(mcq_bank.FOUNDATION_TOPICS) - relevant]
    ranked = sorted((q for q in mcq_bank.TECHNICAL if q["text"] not in exclude),
                    key=lambda q: -(_technical_score(q, difficulty, set(role_topics), selected, missing, resume) + rng.random() * 0.9))
    cap = max(2, math.ceil(n / 3))
    chosen, per_topic = [], Counter()

    # First give every relevant topic one question (most important topics first), so that e.g. a Data Analyst
    # interview always includes SQL, Excel and statistics instead of depending on luck.
    role_set = set(role_topics)

    def topic_weight(t):
        return (6 if t in selected else 0) + (4 if t in missing else 0) + (5 if t in role_set else 0) + (2 if t in resume else 0)

    for topic in sorted(relevant, key=lambda t: -(topic_weight(t) + rng.random() * 0.5)):
        if len(chosen) >= n:
            break
        best = next((q for q in ranked if q["topic"] == topic), None)
        if best is not None:
            chosen.append(best)
            per_topic[topic] += 1

    def take(pool, limit):
        for q in ranked:
            if len(chosen) >= n:
                return
            if q["topic"] in pool and q not in chosen and (limit is None or per_topic[q["topic"]] < limit):
                chosen.append(q)
                per_topic[q["topic"]] += 1

    for pool in pools:
        take(pool, cap)     # spread over topics first ...
        take(pool, None)    # ... then relax the per-topic cap if the pool is small
    return chosen


def _pick_situational(n, interview_type, difficulty, rng):
    order = {"hr": [mcq_bank.HR, mcq_bank.BEHAVIORAL], "behavioral": [mcq_bank.BEHAVIORAL, mcq_bank.HR]}.get(
        interview_type, [mcq_bank.HR, mcq_bank.BEHAVIORAL])
    chosen = []
    if interview_type == "mixed":
        pool = sorted(mcq_bank.HR + mcq_bank.BEHAVIORAL, key=lambda q: _soft_key(q, difficulty, rng))
        return pool[:n]
    for group in order:
        for q in sorted(group, key=lambda q: _soft_key(q, difficulty, rng)):
            if len(chosen) < n:
                chosen.append(q)
    return chosen


def _soft_key(q, difficulty, rng):
    gap = abs(mcq_bank.LEVELS[q["difficulty"]] - mcq_bank.LEVELS[difficulty])
    return gap - rng.random() * 0.9


def _mcq_selection(role, interview_type, difficulty, n, topics, resume_skills, missing_skills, rng):
    """Exactly n multiple-choice questions (n may be small or 0 when written answers fill the rest of the interview)."""
    if n <= 0:
        return []
    selected = mcq_bank.canonical_topics(topics)
    missing = mcq_bank.canonical_topics(missing_skills)
    resume = mcq_bank.canonical_topics(resume_skills)
    role_topics = mcq_bank.topics_for_role(role)

    if interview_type == "technical":
        n_soft = 0
    elif interview_type == "mixed":
        n_soft = min(n, max(2, round(n * 0.2)))
    else:                                   # "hr" / "behavioral"
        n_soft = n
    soft = _pick_situational(n_soft, interview_type, difficulty, rng)
    tech = _pick_technical(n - len(soft), difficulty, role_topics, selected, missing, resume, rng)
    if len(soft) + len(tech) < n:           # e.g. a 20-question HR interview: top up with role-related technical questions
        used = {q["text"] for q in tech}
        tech += _pick_technical(n - len(soft) - len(tech), difficulty, role_topics, selected, missing, resume, rng, exclude=used)
    tech.sort(key=lambda q: (mcq_bank.LEVELS[q["difficulty"]], rng.random()))   # easier questions first, like a real interview
    return [_with_shuffled_options(q, rng) for q in tech + soft][:n]


def generate_local_mcqs(role, interview_type, difficulty, count, topics=(), resume_skills=(), missing_skills=(), seed=None):
    """Local multiple-choice questions: [{text, qtype, difficulty, topic, options[4], correct_index, explanation}]."""
    rng = random.Random(seed)
    return _mcq_selection(role, interview_type, difficulty, clamp_count(count), topics, resume_skills, missing_skills, rng)


# ------------------------------------------------------------------------ written answers
ANSWER_FORMATS = ("auto", "mcq", "written")
WRITTEN_SHARE = {"hr": 0.5, "behavioral": 0.5, "mixed": 0.3, "technical": 0.2}   # used by answer_format "auto"


def written_target(interview_type, answer_format, count):
    """How many of the `count` questions should be written answers."""
    if answer_format == "mcq":
        return 0
    if answer_format == "written":
        return count
    return min(count - 1, max(2, round(count * WRITTEN_SHARE.get(interview_type, 0.3))))


def _as_written(item):
    return {"kind": "written", "text": item["text"], "qtype": item["qtype"], "difficulty": item["difficulty"],
            "topic": item.get("topic"), "key_concepts": list(item.get("key_concepts") or []),
            "expected_answer": item.get("expected_answer") or "", "follow_up": item.get("follow_up") or ""}


def _pick_written(n, role, interview_type, difficulty, topics, resume_skills, missing_skills, project_titles, rng):
    """n distinct written-answer questions. HR / behavioural interviews use the HR bank, technical ones the technical bank."""
    if n <= 0:
        return []
    selected = {s for t_ in topics for s in _topic_skills(t_.strip())} | {t_.strip() for t_ in topics}
    resume_set, missing_set, role_set = set(resume_skills), set(missing_skills), set(skills_for_role(role))
    projects = _project_questions(list(project_titles))

    def tech_scorer(q):
        return _relevance(q, selected, resume_set, missing_set, role_set, difficulty)

    def soft_pool():
        order = {"behavioral": ("behavioral", "hr")}.get(interview_type, ("hr", "behavioral"))
        pool = []
        for qtype in order:
            group = [q for q in written_bank.WRITTEN_HR if q["qtype"] == qtype]
            group.sort(key=lambda q: _soft_key(q, difficulty, rng))
            pool.append(group)
        out = []                                   # alternate HR / behavioural so the interview feels varied
        for i in range(max(len(g) for g in pool)):
            out += [g[i] for g in pool if i < len(g)]
        return out

    chosen = []
    if interview_type in ("hr", "behavioral"):
        chosen += projects[:1] if (projects and n >= 4) else []
        chosen += soft_pool()
        if len(chosen) < n:                        # more written questions than the HR bank holds: add technical ones
            chosen += _take(written_bank.WRITTEN_TECH, n, rng, tech_scorer)
    elif interview_type == "mixed":
        n_tech = n // 3
        chosen += projects[:1] if (projects and n_tech >= 1) else []
        chosen += _take(written_bank.WRITTEN_TECH, max(n_tech, 0), rng, tech_scorer)
        chosen += soft_pool()
        chosen += _take(written_bank.WRITTEN_TECH, n, rng, tech_scorer)
    else:                                          # technical
        chosen += projects[:1] if (projects and n >= 3) else []
        chosen += _take(written_bank.WRITTEN_TECH, n, rng, tech_scorer)
        chosen += soft_pool()
    unique, seen = [], set()
    for q in chosen:
        if q["text"] not in seen:
            seen.add(q["text"])
            unique.append(q)
    return [_as_written(q) for q in unique[:n]]


def _interleave(mcqs, written):
    """Spread the written questions evenly between the multiple-choice ones (a real interview alternates styles)."""
    total = len(mcqs) + len(written)
    slots = {min(total - 1, (k + 1) * total // (len(written) + 1)) for k in range(len(written))}
    k = 0
    while len(slots) < len(written):               # rare collision: take the next free slot
        k = (k + 1) % total
        slots.add(k)
    out, mi, wi = [], 0, 0
    for i in range(total):
        if i in slots and wi < len(written):
            out.append(written[wi]); wi += 1
        else:
            out.append(mcqs[mi]); mi += 1
    return out


def generate_local_mixed(role, interview_type, difficulty, count, topics=(), resume_skills=(), missing_skills=(),
                         answer_format="auto", project_titles=(), seed=None):
    """Local interview of MCQ and written-answer questions. Every item has kind 'mcq' or 'written'."""
    rng = random.Random(seed)
    count = clamp_count(count)
    answer_format = answer_format if answer_format in ANSWER_FORMATS else "auto"
    written = _pick_written(written_target(interview_type, answer_format, count), role, interview_type, difficulty, topics,
                            resume_skills, missing_skills, project_titles, rng)
    mcqs = _mcq_selection(role, interview_type, difficulty, count - len(written), topics, resume_skills, missing_skills, rng)
    if not written:
        return mcqs
    if not mcqs:
        return written
    return _interleave(mcqs, written)


def _ai_mcq_prompt(role, interview_type, difficulty, count, topics, resume_skills, missing_skills, jd_text):
    r = ai_provider.redact_personal_info
    return (
        f"Create {count} distinct multiple-choice mock-interview questions.\n"
        f"Role: {role}\nInterview type: {interview_type}\nDifficulty: {difficulty}\n"
        f"Topics to practise: {', '.join(topics) or 'none specified'}\n"
        f"Candidate skills: {', '.join(list(resume_skills)[:20]) or 'unknown'}\n"
        f"Skills the job wants that the candidate lacks: {', '.join(list(missing_skills)[:10]) or 'none'}\n"
        f"Job description excerpt: {r((jd_text or '')[:1200])}\n\n"
        'Return ONLY JSON: {"questions":[{"text":"...","type":"technical|hr|behavioral","topic":"short topic",'
        '"options":["exactly four different answers"],"correct_index":0,"explanation":"1-2 sentences why the answer is correct"}]}. '
        "Each question must have exactly one clearly correct option and three plausible but wrong options. "
        "For 'mixed' interviews include a few behavioural/HR questions. Do not ask for personal data.")


def generate_questions(role, interview_type, difficulty, count=DEFAULT_QUESTIONS, topics=(), resume_skills=(), missing_skills=(),
                       project_titles=(), jd_text="", answer_format="auto"):
    """Return (questions, mode, note) for a mixed multiple-choice + written-answer interview.

    mode is the provider name or 'local'; note explains a fallback. The list is either at least MIN_QUESTIONS long or
    empty (never a short interview): AI answers that are incomplete are topped up from the local bank, and if even that
    cannot reach the minimum the caller gets [] and must not start the interview. Written questions always come from the
    local written bank (they carry the reference points used when the answer is evaluated).
    """
    count, note = clamp_count(count), None
    answer_format = answer_format if answer_format in ANSWER_FORMATS else "auto"
    rng = random.Random()
    written = _pick_written(written_target(interview_type, answer_format, count), role, interview_type, difficulty, topics,
                            resume_skills, missing_skills, project_titles, rng)
    n_mcq = count - len(written)
    mcqs, mode = [], "local"
    if n_mcq > 0 and ai_provider.is_ai_enabled():
        try:
            data = ai_provider.generate_json(
                "You are an experienced interviewer. Reply with valid JSON only.",
                _ai_mcq_prompt(role, interview_type, difficulty, n_mcq, topics, resume_skills, missing_skills, jd_text))
            mcqs = ai_provider.validate_ai_mcqs(data, n_mcq)
            for q in mcqs:
                q["kind"], q["difficulty"] = "mcq", difficulty
                correct = q["options"][q["correct_index"]]
                rng.shuffle(q["options"])
                q["correct_index"] = q["options"].index(correct)
            mode = ai_provider.get_ai_status()["mode"]
            if len(mcqs) < n_mcq:           # top up from the local bank so the interview is never short
                have = {q["text"].lower() for q in mcqs}
                extra = _mcq_selection(role, interview_type, difficulty, n_mcq * 2, topics, resume_skills, missing_skills, rng)
                mcqs += [q for q in extra if q["text"].lower() not in have][:n_mcq - len(mcqs)]
        except ai_provider.AIError as exc:
            note = f"AI question generation was unavailable ({exc}) so the local question bank was used."
            log.info("Falling back to local questions: %s", exc)
            mcqs, mode = [], "local"
    if n_mcq > 0 and not mcqs:
        mcqs = _mcq_selection(role, interview_type, difficulty, n_mcq, topics, resume_skills, missing_skills, rng)
    questions = _interleave(mcqs[:n_mcq], written) if (mcqs and written) else (mcqs[:n_mcq] or written)
    if len(questions) < MIN_QUESTIONS:
        return [], "local", note
    return questions[:count], mode, note
