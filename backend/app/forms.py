"""Flask-WTF forms. Every POST form also gets CSRF protection from FlaskForm."""
import re

from flask_wtf import FlaskForm
from wtforms import IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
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


class AnalyzeForm(FlaskForm):
    job_title = StringField("Target job title", validators=[DataRequired(), Length(min=2, max=150)])
    company = StringField("Target company (optional)", validators=[Optional(), Length(max=150)])
    job_description = TextAreaField("Job description", validators=[DataRequired(), Length(min=40, max=15000,
                                    message="Please paste the full job description (at least 40 characters).")])
    submit = SubmitField("Run ATS & skill-gap analysis")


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
