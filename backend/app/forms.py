"""Flask-WTF forms. Every POST form also gets CSRF protection from FlaskForm."""
import re

from flask_wtf import FlaskForm
from wtforms import DateField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, ValidationError

from .models import User


def strong_password(form, field):
    value = field.data or ""
    if not (re.search(r"[A-Za-z]", value) and re.search(r"\d", value)):
        raise ValidationError("Password must contain at least one letter and one number.")


class RegisterForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=190)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128), strong_password])
    confirm = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password", "Passwords do not match.")])
    submit = SubmitField("Create account")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.strip().lower()).first():
            raise ValidationError("An account with this email already exists.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class ProfileForm(FlaskForm):
    name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=100)])
    target_role = StringField("Target job role", validators=[Optional(), Length(max=150)])
    career_goals = TextAreaField("Career goals", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Save profile")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    new_password = PasswordField("New password", validators=[DataRequired(), Length(min=8, max=128), strong_password])
    confirm = PasswordField("Confirm new password", validators=[DataRequired(), EqualTo("new_password", "Passwords do not match.")])
    submit = SubmitField("Change password")


class DeleteAccountForm(FlaskForm):
    password = PasswordField("Confirm with your password", validators=[DataRequired()])
    submit = SubmitField("Delete my account")


class ResumeUploadForm(FlaskForm):
    # The file itself is validated manually in the route (type, size, content, emptiness)
    submit = SubmitField("Upload & analyse")


class ResumeTextCorrectionForm(FlaskForm):
    text = TextAreaField("Review and correct extracted text", validators=[DataRequired(), Length(max=500000)])
    submit = SubmitField("Save corrected text")


class AnalyzeForm(FlaskForm):
    job_title = StringField("Target job title (optional)", validators=[Optional(), Length(max=150)])
    company = StringField("Target company (optional)", validators=[Optional(), Length(max=150)])
    job_description = TextAreaField("Job description (optional)", validators=[Optional(), Length(max=15000)])
    submit = SubmitField("Run ATS & skill-gap analysis")

    def validate_job_title(self, field):
        value = (field.data or "").strip()
        if value and len(value) < 2:
            raise ValidationError("Enter at least 2 characters for the target job title, or leave it blank.")

    def validate_job_description(self, field):
        value = (field.data or "").strip()
        if value and len(value) < 40:
            raise ValidationError(
                "Please paste the full job description (at least 40 characters), or leave it blank for a resume-only analysis."
            )


class InterviewConfigForm(FlaskForm):
    job_role = StringField("Target job role", validators=[DataRequired(), Length(min=2, max=150)])
    interview_type = SelectField("Interview type", choices=[
        ("technical", "Technical"), ("mixed", "Mixed: technical + HR"),
        ("hr", "HR & behavioural")], validators=[DataRequired()])
    answer_format = SelectField("Question style", choices=[
        ("auto", "Smart mix: multiple choice + written answers (recommended)"),
        ("mcq", "Multiple choice only"), ("written", "Written / spoken answers only")],
        default="auto", validators=[DataRequired()])
    difficulty = SelectField("Difficulty", choices=[
        ("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")],
        validators=[DataRequired()])
    num_questions = IntegerField("Number of questions", default=10, validators=[
        DataRequired(message="Enter how many questions you want (10 to 20)."),
        NumberRange(min=10, max=20, message="An interview has at least 10 and at most 20 questions.")])
    topics = StringField("Skills / topics to practise (comma separated)", validators=[Optional(), Length(max=300)])
    resume_id = SelectField("Resume to personalise with", coerce=int, validators=[Optional()])
    submit = SubmitField("Start interview")


class EmptyForm(FlaskForm):
    """Used only for CSRF-protected POST buttons (delete, toggle, finish ...)."""


class PreparationPlanForm(FlaskForm):
    target_role = StringField("Target job role", validators=[DataRequired(), Length(min=2, max=150)])
    duration_days = SelectField("Plan length", choices=[(7, "7 days"), (15, "15 days"), (30, "30 days")],
                                coerce=int, validators=[DataRequired()])
    target_date = DateField("Target interview date (optional)", validators=[Optional()], format="%Y-%m-%d")
    daily_minutes = IntegerField("Available study time per day (minutes)", default=60, validators=[
        DataRequired(), NumberRange(min=15, max=240)])
    difficulty = SelectField("Preferred difficulty", choices=[
        ("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")],
        validators=[DataRequired()])
    submit = SubmitField("Generate plan")


class ResumeDraftForm(FlaskForm):
    title = StringField("Draft name", validators=[DataRequired(), Length(min=2, max=150)])
    full_name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=150)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=190)])
    phone = StringField("Phone", validators=[Optional(), Length(max=60)])
    location = StringField("Location", validators=[Optional(), Length(max=150)])
    target_role = StringField("Target role", validators=[Optional(), Length(max=150)])
    summary = TextAreaField("Professional summary", validators=[Optional(), Length(max=2500)])
    skills = TextAreaField("Technical skills", validators=[Optional(), Length(max=3500)])
    education = TextAreaField("Education", validators=[Optional(), Length(max=5000)])
    experience = TextAreaField("Work experience and internships", validators=[Optional(), Length(max=7000)])
    projects = TextAreaField("Projects", validators=[Optional(), Length(max=7000)])
    certifications = TextAreaField("Certifications", validators=[Optional(), Length(max=3500)])
    achievements = TextAreaField("Achievements", validators=[Optional(), Length(max=3500)])
    portfolio = TextAreaField("Portfolio links", validators=[Optional(), Length(max=1500)])
    submit = SubmitField("Save new version")
