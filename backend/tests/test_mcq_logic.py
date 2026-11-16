"""Multiple-choice interview rules that need no database: question bank, generator, scoring, report, AI validation."""
from app.services import ai_provider, mcq_bank, quiz
from app.services.interview_generator import clamp_count, generate_local_mcqs

ROLES = ["Data Analyst", "Data Scientist", "Machine Learning Engineer", "Python Developer", "Full Stack Developer",
         "Frontend Developer", "Backend Developer", "Java Developer", "DevOps Engineer", "Software Engineer",
         "Web Developer", "JavaScript Developer", "Chef"]
LEVELS = ("beginner", "intermediate", "advanced")
TYPES = ("technical", "mixed", "hr", "behavioral")


# --------------------------------------------------------------------------- question bank
def test_every_bank_question_is_complete():
    assert len(mcq_bank.TECHNICAL) >= 100 and len(mcq_bank.HR) + len(mcq_bank.BEHAVIORAL) >= 10
    texts = [q["text"] for q in mcq_bank.ALL_QUESTIONS]
    assert len(texts) == len(set(texts))
    for q in mcq_bank.ALL_QUESTIONS:
        options = [q["correct"]] + q["wrong"]
        assert len(options) == 4 and len({o.strip().lower() for o in options}) == 4, q["text"]
        assert q["explanation"].strip() and q["topic"].strip() and q["difficulty"] in LEVELS, q["text"]


def test_role_topics_cover_the_roles_the_app_knows():
    assert "SQL" in mcq_bank.topics_for_role("Data Analyst") and "Excel" in mcq_bank.topics_for_role("Data Analyst")
    assert "Java" in mcq_bank.topics_for_role("Java Developer")
    assert "JavaScript" in mcq_bank.topics_for_role("JavaScript Developer") and "Java" not in mcq_bank.topics_for_role("JavaScript Developer")
    assert mcq_bank.topics_for_role("Chef")  # unknown roles still get a sensible default list


# ------------------------------------------------------------------------ generation rules
def test_minimum_default_and_maximum_number_of_questions():
    assert quiz.MIN_QUESTIONS == 10 and quiz.DEFAULT_QUESTIONS == 10
    assert clamp_count(None) == 10 and clamp_count("abc") == 10
    assert clamp_count(3) == 10 and clamp_count(0) == 10 and clamp_count(-5) == 10   # never below 10
    assert clamp_count(14) == 14 and clamp_count(99) == quiz.MAX_QUESTIONS


def test_every_role_level_and_type_gets_enough_valid_unique_questions():
    for role in ROLES:
        for level in LEVELS:
            for kind in TYPES:
                for requested in (None, 3, 10, 15, 20):
                    qs = generate_local_mcqs(role, kind, level, requested, seed=len(role) + len(level))
                    label = (role, level, kind, requested)
                    assert len(qs) == clamp_count(requested) and len(qs) >= 10, label
                    assert len({q["text"] for q in qs}) == len(qs), label          # no repeats inside one interview
                    for q in qs:
                        assert len(q["options"]) == 4 and len(set(q["options"])) == 4, label
                        assert 0 <= q["correct_index"] <= 3 and q["explanation"] and q["topic"], label


def test_correct_option_matches_the_bank_and_its_position_varies():
    bank = {q["text"]: q for q in mcq_bank.ALL_QUESTIONS}
    seen_positions = set()
    for seed in range(30):
        for q in generate_local_mcqs("Python Developer", "technical", "intermediate", 10, seed=seed):
            assert q["options"][q["correct_index"]] == bank[q["text"]]["correct"]
            seen_positions.add(q["correct_index"])
    assert seen_positions == {0, 1, 2, 3}   # the right answer is not always "A"


def test_data_analyst_interview_covers_the_data_topics():
    needed = {"SQL", "Excel", "Python", "Statistics", "Data Cleaning", "Data Visualization", "Analytical Thinking"}
    for seed in range(20):
        topics = {q["topic"] for q in generate_local_mcqs("Data Analyst", "technical", "intermediate", 10, seed=seed)}
        assert needed <= topics, topics


def test_questions_stay_relevant_to_the_role():
    allowed = set(mcq_bank.topics_for_role("Data Analyst")) | set(mcq_bank.FOUNDATION_TOPICS)
    for seed in range(20):
        for q in generate_local_mcqs("Data Analyst", "technical", "beginner", 20, seed=seed):
            assert q["topic"] in allowed and q["qtype"] == "technical", q["topic"]
    front = {q["topic"] for q in generate_local_mcqs("Frontend Developer", "technical", "intermediate", 10, seed=1)}
    assert {"JavaScript", "HTML & CSS", "React"} <= front and "Statistics" not in front and "Machine Learning" not in front


def test_chosen_topics_and_skill_gaps_are_included():
    qs = generate_local_mcqs("Python Developer", "technical", "intermediate", 10, topics=["Docker"], missing_skills=["Machine Learning"], seed=4)
    topics = {q["topic"] for q in qs}
    assert "Docker & DevOps" in topics and "Machine Learning" in topics


def test_difficulty_is_respected():
    qs = generate_local_mcqs("Data Analyst", "technical", "advanced", 10, seed=2)
    assert sum(1 for q in qs if q["difficulty"] == "advanced") >= 6
    qs = generate_local_mcqs("Data Analyst", "technical", "beginner", 10, seed=2)
    assert sum(1 for q in qs if q["difficulty"] == "beginner") >= 5


def test_interview_types():
    hr = generate_local_mcqs("Any Role", "hr", "intermediate", 10, seed=1)
    assert all(q["qtype"] in ("hr", "behavioral") for q in hr)
    mixed = generate_local_mcqs("Data Analyst", "mixed", "intermediate", 10, seed=1)
    assert any(q["qtype"] == "technical" for q in mixed) and any(q["qtype"] in ("hr", "behavioral") for q in mixed)
    long_hr = generate_local_mcqs("Data Analyst", "hr", "intermediate", 20, seed=1)   # more than the situational bank holds
    assert len(long_hr) == 20


# ------------------------------------------------------------------------- choice handling
def test_parse_choice_accepts_only_one_valid_option():
    assert [quiz.parse_choice(v) for v in ("0", "1", "2", "3", " 2 ")] == [0, 1, 2, 3, 2]
    for bad in (None, "", " ", "4", "-1", "A", "a", "1 2", "1,2", "2.0", "99", "٣", "<script>", "0; DROP TABLE"):
        assert quiz.parse_choice(bad) is None, bad


def test_grade_uses_only_the_stored_answer():
    assert quiz.grade(2, 2) is True and quiz.grade(1, 2) is False
    assert quiz.grade(None, 2) is False and quiz.grade(2, None) is False


# ------------------------------------------------------------------------- score and report
def _rows(correct, wrong, skipped, topics=("SQL", "Python")):
    rows = []
    for i in range(correct + wrong + skipped):
        rows.append({"position": i + 1, "topic": topics[i % len(topics)], "qtype": "technical", "difficulty": "intermediate",
                     "answered": i < correct + wrong, "correct": i < correct})
    return rows


def test_score_formula_correct_over_total_times_100():
    for correct, expected in ((8, 80.0), (6, 60.0), (10, 100.0), (0, 0.0), (1, 10.0)):
        report = quiz.build_quiz_report(_rows(correct, 10 - correct, 0), 10)
        assert report["percentage"] == expected and report["correct"] == correct and report["incorrect"] == 10 - correct
        assert report["unanswered"] == 0 and report["avg_score"] == expected / 10 and report["marks_per_question"] == 10.0


def test_unanswered_questions_earn_nothing_and_are_not_correct():
    report = quiz.build_quiz_report(_rows(4, 1, 5), 10)           # finished early: 5 answered, 4 right, 5 skipped
    assert (report["answered"], report["correct"], report["incorrect"], report["unanswered"]) == (5, 4, 1, 5)
    assert report["percentage"] == 40.0                            # 4 / 10 x 100, not 4 / 5
    assert report["per_question"][9]["correct"] is None            # a skipped question is neither right nor wrong
    assert any("unanswered" in r for r in report["recommendations"])
    assert quiz.build_quiz_report(_rows(0, 0, 10), 10)["percentage"] == 0.0


def test_other_interview_lengths_use_the_same_formula():
    report = quiz.build_quiz_report(_rows(9, 6, 0), 15)
    assert report["percentage"] == 60.0 and report["marks_per_question"] == 6.7


def test_report_topics_strongest_weakest_and_revision_list():
    rows = [{"position": 1, "topic": "SQL", "qtype": "technical", "difficulty": "beginner", "answered": True, "correct": True},
            {"position": 2, "topic": "SQL", "qtype": "technical", "difficulty": "beginner", "answered": True, "correct": True},
            {"position": 3, "topic": "Python", "qtype": "technical", "difficulty": "beginner", "answered": True, "correct": False},
            {"position": 4, "topic": "Python", "qtype": "technical", "difficulty": "beginner", "answered": True, "correct": True},
            {"position": 5, "topic": "Excel", "qtype": "technical", "difficulty": "beginner", "answered": False, "correct": False}]
    report = quiz.build_quiz_report(rows, 5)
    assert [t["topic"] for t in report["strongest"]] == ["SQL"]
    assert [t["topic"] for t in report["weakest"]] == ["Python"] and report["weakest"][0]["accuracy"] == 50.0
    assert report["not_attempted"] == ["Excel"]
    assert report["revise"] == ["Python", "Excel"]
    assert report["level"] and "3 of 5" in report["summary"]


def test_performance_levels_follow_the_percentage():
    labels = [quiz.performance_level(p)[0] for p in (95, 80, 65, 45, 10)]
    assert len(set(labels)) == 5


# ---------------------------------------------------------------------------- AI validation
GOOD_AI = {"text": "Which is a SQL aggregate?", "type": "technical", "topic": "SQL",
           "options": ["COUNT", "WHERE", "FROM", "JOIN"], "correct_index": 0, "explanation": "COUNT aggregates rows."}


def test_ai_mcq_validation_keeps_only_well_formed_questions():
    kept = ai_provider.validate_ai_mcqs({"questions": [GOOD_AI]}, 5)
    assert kept[0]["options"] == ["COUNT", "WHERE", "FROM", "JOIN"] and kept[0]["correct_index"] == 0
    broken = [{**GOOD_AI, "options": ["a", "b", "c"]}, {**GOOD_AI, "options": ["a", "a", "b", "c"]}, {**GOOD_AI, "correct_index": 4},
              {**GOOD_AI, "correct_index": True}, {**GOOD_AI, "correct_index": "x"}, {**GOOD_AI, "explanation": ""}, {**GOOD_AI, "text": ""}]
    for item in broken:
        try:
            ai_provider.validate_ai_mcqs({"questions": [item]}, 5)
        except ai_provider.AIError:
            continue
        raise AssertionError(f"accepted a malformed AI question: {item}")
    mixed = ai_provider.validate_ai_mcqs({"questions": [broken[0], GOOD_AI, GOOD_AI]}, 5)   # bad + good + duplicate
    assert len(mixed) == 1
    for bad in ({"questions": "nope"}, {}, [], None):
        try:
            ai_provider.validate_ai_mcqs(bad, 3)
        except ai_provider.AIError:
            continue
        raise AssertionError("accepted a non-list")
