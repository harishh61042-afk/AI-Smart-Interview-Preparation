"""Multiple-choice question bank (local mode and fallback for AI mode).

Every entry has exactly four options (one best answer + three plausible wrong ones), an explanation,
a topic and a difficulty. The data lives in the mcq_data_*.py modules; this module validates it when the
application starts, so a malformed row is caught immediately instead of during somebody's interview.
"""
from . import mcq_data_data, mcq_data_programming, mcq_data_situational, mcq_data_web
from .skills_data import ROLE_SKILLS

OPTION_COUNT = 4
LEVELS = {"beginner": 0, "intermediate": 1, "advanced": 2}


def _build(rows, qtype):
    items, seen = [], set()
    for row in rows:
        if len(row) != 8:
            raise ValueError(f"MCQ row needs 8 fields (topic, level, question, correct, 3 wrong, explanation): {row[:3]}")
        topic, difficulty, text, correct, w1, w2, w3, explanation = row
        options = [correct, w1, w2, w3]
        if difficulty not in LEVELS:
            raise ValueError(f"Unknown difficulty {difficulty!r} in: {text}")
        if any(not str(o).strip() for o in options) or not str(explanation).strip() or not str(text).strip():
            raise ValueError(f"Empty text in MCQ: {text}")
        if len({str(o).strip().lower() for o in options}) != OPTION_COUNT:
            raise ValueError(f"Options must be four different answers: {text}")
        if text in seen:
            raise ValueError(f"Duplicate question: {text}")
        seen.add(text)
        items.append({"topic": topic, "difficulty": difficulty, "text": text, "correct": correct,
                      "wrong": [w1, w2, w3], "explanation": explanation, "qtype": qtype})
    return items


TECHNICAL = _build(mcq_data_programming.ROWS + mcq_data_data.ROWS + mcq_data_web.ROWS, "technical")
HR = _build(mcq_data_situational.HR_ROWS, "hr")
BEHAVIORAL = _build(mcq_data_situational.BEHAVIORAL_ROWS, "behavioral")
ALL_QUESTIONS = TECHNICAL + HR + BEHAVIORAL
if len({q["text"] for q in ALL_QUESTIONS}) != len(ALL_QUESTIONS):
    raise ValueError("Duplicate question text across the MCQ data modules")

TECHNICAL_TOPICS = sorted({q["topic"] for q in TECHNICAL})

# Words people type (or that appear in resumes / job descriptions) -> the topic names used above.
_ALIASES = {
    "python": "Python", "numpy": "Python", "flask": "REST API", "django": "REST API", "fastapi": "REST API",
    "rest": "REST API", "rest api": "REST API", "api": "REST API", "spring boot": "REST API", "express": "REST API",
    "oop": "OOP", "object oriented": "OOP", "object-oriented": "OOP", "c++": "OOP", "c#": "OOP",
    "data structures": "Data Structures", "dsa": "Data Structures", "algorithms": "Data Structures",
    "problem solving": "Problem Solving", "java": "Java", "git": "Git", "github": "Git", "security": "Security",
    "sql": "SQL", "mysql": "SQL", "postgresql": "SQL", "postgres": "SQL", "sqlite": "SQL", "oracle": "SQL", "database": "SQL",
    "excel": "Excel", "statistics": "Statistics", "probability": "Statistics",
    "pandas": "Data Cleaning", "data cleaning": "Data Cleaning", "data wrangling": "Data Cleaning",
    "data analysis": "Analytical Thinking", "analytics": "Analytical Thinking", "analytical thinking": "Analytical Thinking",
    "data visualization": "Data Visualization", "data visualisation": "Data Visualization", "power bi": "Data Visualization",
    "tableau": "Data Visualization", "matplotlib": "Data Visualization", "visualization": "Data Visualization",
    "machine learning": "Machine Learning", "ml": "Machine Learning", "scikit-learn": "Machine Learning",
    "deep learning": "Machine Learning", "tensorflow": "Machine Learning", "pytorch": "Machine Learning", "nlp": "Machine Learning",
    "html": "HTML & CSS", "css": "HTML & CSS", "html & css": "HTML & CSS", "bootstrap": "HTML & CSS",
    "javascript": "JavaScript", "js": "JavaScript", "node.js": "JavaScript", "nodejs": "JavaScript", "typescript": "JavaScript",
    "react": "React", "docker": "Docker & DevOps", "kubernetes": "Docker & DevOps", "ci/cd": "Docker & DevOps",
    "devops": "Docker & DevOps", "docker & devops": "Docker & DevOps", "aws": "Docker & DevOps", "azure": "Docker & DevOps",
    "linux": "Linux", "bash": "Linux",
}
for _topic in TECHNICAL_TOPICS:
    _ALIASES.setdefault(_topic.lower(), _topic)


def canonical_topic(name):
    """Map a skill / topic the user typed to a bank topic name, or None when the bank has nothing for it."""
    return _ALIASES.get((name or "").strip().lower())


def canonical_topics(names):
    return {t for t in (canonical_topic(n) for n in (names or ())) if t}


FOUNDATION_TOPICS = ["Problem Solving", "Data Structures", "OOP", "SQL", "Git", "Python"]
GENERIC_ROLE_TOPICS = ["Problem Solving", "Data Structures", "OOP", "SQL", "Git", "Python"]

ROLE_TOPICS = {
    "data analyst": ["SQL", "Excel", "Python", "Statistics", "Data Cleaning", "Data Visualization", "Analytical Thinking"],
    "data scientist": ["Python", "Statistics", "Machine Learning", "Data Cleaning", "SQL", "Data Visualization"],
    "machine learning engineer": ["Python", "Machine Learning", "Statistics", "Data Cleaning", "Data Structures", "SQL"],
    "python developer": ["Python", "OOP", "Data Structures", "SQL", "REST API", "Git", "Security"],
    "full stack developer": ["JavaScript", "HTML & CSS", "React", "REST API", "SQL", "Git", "Security"],
    "frontend developer": ["HTML & CSS", "JavaScript", "React", "Git", "Problem Solving"],
    "backend developer": ["Python", "SQL", "REST API", "Security", "Data Structures", "Docker & DevOps", "Git"],
    "java developer": ["Java", "OOP", "Data Structures", "SQL", "REST API", "Git"],
    "devops engineer": ["Docker & DevOps", "Linux", "Git", "Security", "Python"],
    "software engineer": ["Data Structures", "OOP", "Problem Solving", "SQL", "Git", "Python"],
    "web developer": ["HTML & CSS", "JavaScript", "REST API", "Git", "Security", "SQL"],
}
# Looser matches for job titles that are not exactly one of the keys above.
_ROLE_KEYWORDS = [
    (("data analyst", "analyst", "analytics", "business intelligence"), "data analyst"),
    (("data scien",), "data scientist"),
    (("machine learning", " ml ", "ai engineer", "ai/ml", "deep learning"), "machine learning engineer"),
    (("devops", " sre ", "cloud", "site reliability", "infrastructure"), "devops engineer"),
    (("javascript", "typescript", "node"), "web developer"),
    (("java",), "java developer"),
    (("full stack", "fullstack", "full-stack"), "full stack developer"),
    (("front end", "frontend", "front-end", "ui developer", "react"), "frontend developer"),
    (("back end", "backend", "back-end"), "backend developer"),
    (("python", "django", "flask"), "python developer"),
    (("web",), "web developer"),
    (("software", "developer", "programmer", "engineer", " sde "), "software engineer"),
]
assert all(key in ROLE_TOPICS for _k, key in _ROLE_KEYWORDS)
assert set(ROLE_TOPICS) >= set(ROLE_SKILLS), "every role known to the skill dictionary needs a topic list"
assert all(t in TECHNICAL_TOPICS for topics in ROLE_TOPICS.values() for t in topics)


def topics_for_role(role):
    """Bank topics that matter for a job title (always non-empty)."""
    low = f" {(role or '').lower().strip()} "
    for key, topics in ROLE_TOPICS.items():
        if key in low:
            return list(topics)
    for words, key in _ROLE_KEYWORDS:
        if any(w in low for w in words):
            return list(ROLE_TOPICS[key])
    return list(GENERIC_ROLE_TOPICS)
