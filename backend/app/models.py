"""SQLAlchemy models.

Data-retention policy (also documented in README):
* Deleting a RESUME removes the uploaded file, the extracted text and the parsed
  profile (they contain personal data). ATS evaluations, skill-gap analyses and
  interview sessions made from it are KEPT as history (their resume link is set
  to NULL / the row is only flagged deleted).
* Deleting a USER ACCOUNT removes everything that belongs to that user.
"""
from datetime import date, datetime, timezone
import uuid

from flask_login import UserMixin
from sqlalchemy.dialects import mysql
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager

# LONGTEXT on MySQL (resume text / job descriptions can exceed 64 KB), TEXT elsewhere
BigText = db.Text().with_variant(mysql.LONGTEXT(), "mysql")


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)


# --------------------------------------------------------------------------- users
class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(190), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    target_role = db.Column(db.String(150))
    career_goals = db.Column(db.Text)

    resumes = db.relationship("Resume", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    evaluations = db.relationship("ATSEvaluation", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    skill_gaps = db.relationship("SkillGapAnalysis", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    sessions = db.relationship("InterviewSession", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    recommendations = db.relationship("CareerRecommendation", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    saved_jobs = db.relationship("SavedJob", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    preparation_plans = db.relationship("PreparationPlan", backref="user", cascade="all, delete-orphan", lazy="dynamic")
    resume_drafts = db.relationship("ResumeDraft", backref="user", cascade="all, delete-orphan", lazy="dynamic")

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    @property
    def first_name(self):
        return (self.name or "").split(" ")[0]

    @property
    def initials(self):
        parts = [p for p in (self.name or "?").split() if p]
        return "".join(p[0] for p in parts[:2]).upper() or "?"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ------------------------------------------------------------------------- resumes
class Resume(TimestampMixin, db.Model):
    __tablename__ = "resumes"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(80), nullable=False, unique=True)
    file_type = db.Column(db.String(10), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    version = db.Column(db.Integer, default=1, nullable=False)
    raw_text = db.Column(BigText)
    extracted_text = db.Column(BigText)
    extraction_method = db.Column(db.String(30))
    extraction_quality = db.Column(db.Float)
    extraction_warnings = db.Column(db.JSON)
    deleted_at = db.Column(db.DateTime, index=True)  # soft delete: file + text are wiped

    analysis = db.relationship("ResumeAnalysis", backref="resume", uselist=False, cascade="all, delete-orphan")

    @property
    def is_deleted(self):
        return self.deleted_at is not None


class ResumeFile(db.Model):
    """Private original bytes stored separately from normally queried resume metadata."""

    __tablename__ = "resume_files"
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="CASCADE"), primary_key=True)
    size_bytes = db.Column(db.Integer, nullable=False)
    data = db.Column(db.LargeBinary().with_variant(mysql.MEDIUMBLOB(), "mysql"), nullable=False)


class ResumeStorageUsage(db.Model):
    """Singleton counter updated transactionally with the stored originals."""

    __tablename__ = "resume_storage_usage"
    id = db.Column(db.Integer, primary_key=True)
    used_bytes = db.Column(db.BigInteger, nullable=False, default=0)


class ResumeDraft(db.Model):
    """User-approved editable resume snapshot; each save creates a new immutable version."""
    __tablename__ = "resume_drafts"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    draft_key = db.Column(db.String(36), nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    version = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (db.UniqueConstraint("draft_key", "version", name="uq_resume_draft_version"),)


class ResumeAnalysis(TimestampMixin, db.Model):
    """Structured information parsed from a resume (one row per resume)."""
    __tablename__ = "resume_analyses"
    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, unique=True)
    candidate_name = db.Column(db.String(150))
    email = db.Column(db.String(190))
    phone = db.Column(db.String(40))
    word_count = db.Column(db.Integer, default=0)
    sections = db.Column(db.JSON, default=dict)       # {"education": "text", ...}
    education = db.Column(db.JSON, default=list)
    experience = db.Column(db.JSON, default=list)
    projects = db.Column(db.JSON, default=list)
    certifications = db.Column(db.JSON, default=list)
    skills = db.Column(db.JSON, default=dict)         # {category: [skill, ...]}
    soft_skills = db.Column(db.JSON, default=list)
    keywords = db.Column(db.JSON, default=list)
    format_checks = db.Column(db.JSON, default=list)  # [{"label","passed","points","max","tip"}]


# ---------------------------------------------------------------------- ATS results
class ATSEvaluation(TimestampMixin, db.Model):
    __tablename__ = "ats_evaluations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="SET NULL"), index=True)
    resume_label = db.Column(db.String(255))  # snapshot, survives resume deletion
    job_title = db.Column(db.String(150), nullable=False)
    company = db.Column(db.String(150))
    job_description = db.Column(BigText, nullable=False)
    overall_score = db.Column(db.Float, nullable=False)
    keyword_score = db.Column(db.Float, nullable=False)
    section_score = db.Column(db.Float, nullable=False)
    format_score = db.Column(db.Float, nullable=False)
    skills_score = db.Column(db.Float, nullable=False)
    cosine_similarity = db.Column(db.Float, default=0.0)
    matched_keywords = db.Column(db.JSON, default=list)
    missing_keywords = db.Column(db.JSON, default=list)
    explanation = db.Column(db.JSON, default=list)
    missing_sections = db.Column(db.JSON, default=list)
    weights = db.Column(db.JSON, default=dict)

    resume = db.relationship("Resume", backref=db.backref("evaluations", lazy="dynamic", passive_deletes=True))
    skill_gap = db.relationship("SkillGapAnalysis", backref="evaluation", uselist=False, cascade="all, delete-orphan")
    suggestions = db.relationship("ResumeSuggestion", backref="evaluation", cascade="all, delete-orphan",
                                  order_by="ResumeSuggestion.id")


class SkillGapAnalysis(TimestampMixin, db.Model):
    __tablename__ = "skill_gap_analyses"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("ats_evaluations.id", ondelete="CASCADE"), nullable=False, unique=True)
    job_title = db.Column(db.String(150), nullable=False)
    required_count = db.Column(db.Integer, default=0)
    matched_count = db.Column(db.Integer, default=0)
    coverage_pct = db.Column(db.Float)   # None when no required skills were found
    gap_pct = db.Column(db.Float)
    message = db.Column(db.String(255))

    items = db.relationship("SkillGapItem", backref="analysis", cascade="all, delete-orphan",
                            order_by="SkillGapItem.id")


class SkillGapItem(db.Model):
    __tablename__ = "skill_gap_items"
    id = db.Column(db.Integer, primary_key=True)
    analysis_id = db.Column(db.Integer, db.ForeignKey("skill_gap_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    skill = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    status = db.Column(db.String(10), nullable=False)       # matched | missing | related
    priority = db.Column(db.String(10))                      # High | Medium | Low (missing only)
    reason = db.Column(db.Text)
    learning_topic = db.Column(db.Text)
    practice_idea = db.Column(db.Text)
    related_to = db.Column(db.String(200))                   # for "related": the skill(s) the candidate has
    mentions = db.Column(db.Integer, default=0)

    __table_args__ = (db.UniqueConstraint("analysis_id", "skill", name="uq_gap_item_skill"),)


class ResumeSuggestion(db.Model):
    __tablename__ = "resume_suggestions"
    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("ats_evaluations.id", ondelete="CASCADE"), nullable=False, index=True)
    category = db.Column(db.String(40), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    detail = db.Column(db.Text)
    original_text = db.Column(db.Text)
    suggested_text = db.Column(db.Text)
    is_ai = db.Column(db.Boolean, default=False, nullable=False)


# ------------------------------------------------------------------------ interviews
class InterviewSession(TimestampMixin, db.Model):
    __tablename__ = "interview_sessions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id", ondelete="SET NULL"))
    evaluation_id = db.Column(db.Integer, db.ForeignKey("ats_evaluations.id", ondelete="SET NULL"))
    job_role = db.Column(db.String(150), nullable=False)
    interview_type = db.Column(db.String(20), nullable=False)   # technical|hr|behavioral|mixed
    difficulty = db.Column(db.String(20), nullable=False)       # beginner|intermediate|advanced
    num_questions = db.Column(db.Integer, nullable=False)
    topics = db.Column(db.JSON, default=list)
    status = db.Column(db.String(20), default="in_progress", nullable=False, index=True)
    mode = db.Column(db.String(10), default="local", nullable=False)   # how questions were generated
    avg_score = db.Column(db.Float)      # 0-10 scale (= score_pct / 10 for multiple-choice interviews)
    report = db.Column(db.JSON)
    completed_at = db.Column(db.DateTime)   # started_at is created_at (TimestampMixin)
    # --- multiple-choice mock interview (added in the MCQ update; see app/migrations.py for existing databases)
    quiz_format = db.Column(db.String(10), default="mcq", server_default="text", nullable=False)  # mcq | mixed (MCQ + written) | text (old typed answers)
    correct_count = db.Column(db.Integer)
    incorrect_count = db.Column(db.Integer)
    score_pct = db.Column(db.Float)      # Correct / Total questions x 100, saved when the interview is finished

    questions = db.relationship("InterviewQuestion", backref="session", cascade="all, delete-orphan",
                                order_by="InterviewQuestion.position")

    @property
    def is_mcq(self):
        """True for every interview of the current format (multiple choice, or multiple choice + written answers)."""
        return self.quiz_format in ("mcq", "mixed")

    @property
    def has_written(self):
        return any(q.is_written for q in self.questions)

    @property
    def answered_count(self):
        return sum(1 for q in self.questions if q.answer is not None)

    @property
    def unanswered_count(self):
        return len(self.questions) - self.answered_count


class InterviewQuestion(db.Model):
    __tablename__ = "interview_questions"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    position = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    qtype = db.Column(db.String(20), nullable=False)     # technical | hr | behavioral | project
    difficulty = db.Column(db.String(20), nullable=False)
    topic = db.Column(db.String(80))
    key_concepts = db.Column(db.JSON, default=list)
    expected_answer = db.Column(db.Text)
    follow_up = db.Column(db.Text)
    # --- multiple-choice fields (NULL for old typed-answer questions)
    options = db.Column(db.JSON)             # exactly four answer texts, in the order they are shown (A-D)
    correct_index = db.Column(db.Integer)    # 0-3: the stored correct answer. Never sent to the browser before answering.
    explanation = db.Column(db.Text)
    # --- written-answer questions (added in the written-answer update; key_concepts / expected_answer / follow_up above hold the
    #     reference points used when the answer is evaluated). Existing rows are multiple choice.
    kind = db.Column(db.String(10), default="mcq", server_default="mcq", nullable=False)   # mcq | written

    @property
    def is_written(self):
        return self.kind == "written"

    answer = db.relationship("InterviewAnswer", backref="question", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (db.UniqueConstraint("session_id", "position", name="uq_question_position"),)


class InterviewAnswer(db.Model):
    __tablename__ = "interview_answers"
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey("interview_questions.id", ondelete="CASCADE"), nullable=False, unique=True)
    text = db.Column(db.Text, nullable=False)     # typed/spoken written answer, or the text of the selected option
    input_method = db.Column(db.String(10))       # written answers: "typed" | "voice" (voice = filled by the microphone button)
    submitted_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    selected_index = db.Column(db.Integer)        # 0-3, multiple-choice answers only
    is_correct = db.Column(db.Boolean)            # decided on the server by comparing with InterviewQuestion.correct_index

    evaluation = db.relationship("AnswerEvaluation", backref="answer", uselist=False, cascade="all, delete-orphan")


class AnswerEvaluation(db.Model):
    __tablename__ = "answer_evaluations"
    id = db.Column(db.Integer, primary_key=True)
    answer_id = db.Column(db.Integer, db.ForeignKey("interview_answers.id", ondelete="CASCADE"), nullable=False, unique=True)
    score = db.Column(db.Float, nullable=False)           # 0-10
    relevance = db.Column(db.Float, default=0)
    correctness = db.Column(db.Float, default=0)
    completeness = db.Column(db.Float, default=0)
    clarity = db.Column(db.Float, default=0)
    examples = db.Column(db.Float, default=0)
    strengths = db.Column(db.JSON, default=list)
    weaknesses = db.Column(db.JSON, default=list)
    missing_concepts = db.Column(db.JSON, default=list)
    suggestions = db.Column(db.JSON, default=list)
    sample_answer = db.Column(db.Text)
    topics_to_revise = db.Column(db.JSON, default=list)
    follow_ups = db.Column(db.JSON, default=list)
    communication = db.Column(db.Float)                   # written answers only (0-10); relevance/completeness are shared columns
    mode = db.Column(db.String(10), default="local", nullable=False)   # local | openai | gemini | mcq
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


# ------------------------------------------------------------------ recommendations
class CareerRecommendation(TimestampMixin, db.Model):
    __tablename__ = "career_recommendations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    source_key = db.Column(db.String(120), nullable=False)   # stable key, e.g. "skill:sql"
    category = db.Column(db.String(30), nullable=False)      # skill|practice|project|certification|interview|next_step
    title = db.Column(db.String(200), nullable=False)
    detail = db.Column(db.Text)
    priority = db.Column(db.String(10), nullable=False)      # High | Medium | Low
    reason = db.Column(db.Text)
    resource_title = db.Column(db.String(200))
    resource_url = db.Column(db.String(300))
    is_active = db.Column(db.Boolean, default=True, nullable=False)  # False = no longer suggested (kept as history)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    completed_at = db.Column(db.DateTime)

    __table_args__ = (db.UniqueConstraint("user_id", "source_key", name="uq_user_reco"),)


class SavedJob(db.Model):
    """A user's explicitly saved live listing. Fields are captured from the signed provider result."""
    __tablename__ = "saved_jobs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    source = db.Column(db.String(30), nullable=False)
    external_id = db.Column(db.String(100), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    company = db.Column(db.String(255))
    location = db.Column(db.String(255))
    apply_url = db.Column(db.String(1000), nullable=False)
    published_at = db.Column(db.DateTime)
    saved_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    __table_args__ = (db.UniqueConstraint("user_id", "source", "external_id", name="uq_user_saved_job"),)


class PreparationPlan(TimestampMixin, db.Model):
    __tablename__ = "preparation_plans"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role = db.Column(db.String(150), nullable=False)
    target_date = db.Column(db.Date)
    duration_days = db.Column(db.Integer, nullable=False)
    daily_minutes = db.Column(db.Integer, nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    method_version = db.Column(db.String(30), nullable=False, default="planner-v1")
    tasks = db.relationship("PreparationTask", backref="plan", cascade="all, delete-orphan",
                            order_by="PreparationTask.day_number, PreparationTask.id")


class PreparationTask(db.Model):
    __tablename__ = "preparation_tasks"
    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey("preparation_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    day_number = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    detail = db.Column(db.Text)
    minutes = db.Column(db.Integer, nullable=False)
    source_key = db.Column(db.String(160), nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    completed_at = db.Column(db.DateTime)

    __table_args__ = (db.UniqueConstraint("plan_id", "source_key", name="uq_plan_task_source"),)
