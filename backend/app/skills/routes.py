"""Module 3: skill-gap analysis pages (analyses are created together with the ATS evaluation)."""
from flask import Blueprint, render_template
from flask_login import current_user, login_required

from ..models import SkillGapAnalysis
from ..utils import get_owned_or_404, latest_skill_gap

bp = Blueprint("skills", __name__, url_prefix="/skills")


@bp.route("/")
@login_required
def index():
    latest = latest_skill_gap()
    if latest:
        return _render_gap(latest)
    return render_template("skills/gap.html", analysis=None, history=[])


@bp.route("/<int:analysis_id>")
@login_required
def detail(analysis_id):
    return _render_gap(get_owned_or_404(SkillGapAnalysis, analysis_id))


def _render_gap(analysis):
    history = SkillGapAnalysis.query.filter_by(user_id=current_user.id).order_by(SkillGapAnalysis.created_at.desc()).all()
    groups = {"matched": [], "missing": [], "related": []}
    for it in analysis.items:
        groups[it.status].append(it)
    prio = {"High": 0, "Medium": 1, "Low": 2}
    groups["missing"].sort(key=lambda i: prio.get(i.priority, 3))
    by_category = {}
    for it in analysis.items:
        by_category.setdefault(it.category, {"matched": 0, "missing": 0, "related": 0})[it.status] += 1
    return render_template("skills/gap.html", analysis=analysis, groups=groups, history=history, by_category=by_category)
