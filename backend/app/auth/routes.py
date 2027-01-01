"""Module 1: authentication and profile management."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
import uuid

from ..extensions import db, limiter
from ..forms import ChangePasswordForm, DeleteAccountForm, LoginForm, ProfileForm, RegisterForm
from ..models import User
from ..utils import is_safe_next, remove_file
from ..resume import storage

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(), email=form.email.data.strip().lower())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        session.clear()
        login_user(user)
        flash(f"Welcome, {user.first_name}! Your account has been created. Start by uploading your resume.", "success")
        return redirect(url_for("dashboard.index"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.check_password(form.password.data):
            session.clear()
            login_user(user)
            flash(f"Welcome back, {user.first_name}!", "success")
            nxt = request.args.get("next")
            return redirect(nxt if is_safe_next(nxt) else url_for("dashboard.index"))
        flash("Invalid email or password.", "danger")  # same message for both cases on purpose
    return render_template("auth/login.html", form=form)


@bp.post("/guest")
@limiter.limit("10 per hour")
def guest():
    """Start an isolated temporary account so guest work uses the normal workflow."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard"))
    token = uuid.uuid4().hex
    user = User(name="Guest learner", email=f"guest-{token}@guest.smartprep.local")
    user.set_password(uuid.uuid4().hex)
    db.session.add(user)
    db.session.commit()
    session.clear()
    login_user(user)
    session["guest_session"] = True
    flash("You are exploring as a guest. Your work will be removed when you log out.", "info")
    return redirect(url_for("dashboard.dashboard"))


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    is_guest = session.get("guest_session", False)
    guest_user = db.session.get(User, current_user.id) if is_guest else None
    guest_files = []
    if guest_user and not storage.uses_database():
        guest_files = [r.stored_filename for r in guest_user.resumes if not r.is_deleted]
    logout_user()
    if guest_user:
        if storage.uses_database():
            storage.remove(guest_user.id)
        db.session.delete(guest_user)
        db.session.commit()
        for name in guest_files:
            remove_file(name)
    session.clear()
    flash("Your temporary guest work was cleared." if is_guest else "You have been logged out.", "info")
    return redirect(url_for("dashboard.index"))


@bp.route("/profile")
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    return render_template("auth/profile.html", form=form, pw_form=ChangePasswordForm(), del_form=DeleteAccountForm())


@bp.route("/profile/edit", methods=["POST"])
@login_required
def edit_profile():
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.target_role = (form.target_role.data or "").strip() or None
        current_user.career_goals = (form.career_goals.data or "").strip() or None
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))
    return render_template("auth/profile.html", form=form, pw_form=ChangePasswordForm(), del_form=DeleteAccountForm())


@bp.post("/profile/ai")
@login_required
def ai_preferences():
    from ..services.ai_provider import get_ai_status
    provider = get_ai_status().get("available")
    if provider and request.form.get("provider") == provider:
        session["ai_consent"] = provider
    else:
        session.pop("ai_consent", None)
    flash("AI processing preference saved for this login session.", "success")
    return redirect(url_for("auth.profile"))


@bp.route("/profile/password", methods=["POST"])
@login_required
@limiter.limit("10 per hour")
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Your current password is incorrect.", "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Password changed successfully.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("auth/profile.html", form=ProfileForm(obj=current_user), pw_form=form, del_form=DeleteAccountForm())


@bp.route("/profile/delete", methods=["POST"])
@login_required
@limiter.limit("10 per hour")
def delete_account():
    """Deletes the account and ALL data that belongs to it (documented retention policy)."""
    form = DeleteAccountForm()
    if form.validate_on_submit() and current_user.check_password(form.password.data):
        user = db.session.get(User, current_user.id)
        if storage.uses_database():
            storage.remove(user.id)
            files = []
        else:
            files = [r.stored_filename for r in user.resumes if not r.is_deleted]
        logout_user()
        db.session.delete(user)
        db.session.commit()
        for name in files:
            remove_file(name)
        flash("Your account and all associated data were deleted.", "info")
        return redirect(url_for("dashboard.index"))
    flash("Account was not deleted - the password did not match.", "danger")
    return redirect(url_for("auth.profile"))
