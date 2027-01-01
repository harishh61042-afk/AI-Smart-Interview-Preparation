"""ATS report as a real PDF (ReportLab). Mirrors the .txt report but laid out for reading and sharing."""
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK = colors.HexColor("#17181c")
SOFT = colors.HexColor("#6b6d76")
YELLOW = colors.HexColor("#ffd84a")
LINE = colors.HexColor("#e3e1d6")
GOOD, OK, LOW = colors.HexColor("#2f9e5b"), colors.HexColor("#d9a400"), colors.HexColor("#d64545")

_REPLACE = {"\u2192": "->", "\u2190": "<-", "\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"',
            "\u201d": '"', "\u2022": "-", "\u2026": "...", "\u00a0": " ", "\u2713": "v", "\u2714": "v", "\u2715": "x"}


def _t(value):
    """Safe text for the built-in Helvetica font: swap common symbols, drop what it cannot draw, escape markup."""
    text = "" if value is None else str(value)
    for old, new in _REPLACE.items():
        text = text.replace(old, new)
    text = text.encode("cp1252", "ignore").decode("cp1252")
    return escape(text)


def _score_colour(score):
    return GOOD if score >= 75 else OK if score >= 50 else LOW


def _styles():
    base = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle("h1", parent=base["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, alignment=0,
                             textColor=INK, spaceAfter=2),
        "sub": ParagraphStyle("sub", parent=base["Normal"], fontSize=9.5, leading=13, textColor=SOFT, spaceAfter=10),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16,
                             textColor=INK, spaceBefore=12, spaceAfter=5),
        "p": ParagraphStyle("p", parent=base["Normal"], fontSize=9.5, leading=13.5, textColor=INK),
        "li": ParagraphStyle("li", parent=base["Normal"], fontSize=9.5, leading=13.5, textColor=INK, leftIndent=11,
                             bulletIndent=1, spaceAfter=2),
        "small": ParagraphStyle("small", parent=base["Normal"], fontSize=8.5, leading=12, textColor=SOFT),
        "cell": ParagraphStyle("cell", parent=base["Normal"], fontSize=9.5, leading=12.5, textColor=INK),
        "cellb": ParagraphStyle("cellb", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9.5, leading=12.5,
                                textColor=INK),
    }


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SOFT)
    canvas.drawString(18 * mm, 10 * mm, "SmartPrep - practice estimate, not an official ATS result or a hiring decision.")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_ats_pdf(ev, label=""):
    """Return the PDF bytes for one ATSEvaluation (or any object with the same attributes)."""
    st = _styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=18 * mm, title=f"ATS report - {ev.job_title}", author="SmartPrep")
    width = A4[0] - 36 * mm
    story = []

    role = _t(ev.job_title) + (f" at {_t(ev.company)}" if ev.company else "")
    story += [Paragraph(role, st["h1"]),
              Paragraph(f"Resume: {_t(ev.resume_label or 'n/a')} &nbsp;|&nbsp; Analysed {ev.created_at:%d %b %Y, %H:%M} UTC", st["sub"])]

    # --- overall score banner
    score = float(ev.overall_score or 0)
    mode_note = ("A practice estimate from your resume and the job description you pasted."
                 if ev.job_description else
                 "A resume-only practice estimate based on your current resume (no job description provided).")
    banner = Table([[Paragraph(f'<font size="30"><b>{score:.0f}</b></font><font size="12"> / 100</font>', st["p"]),
                     Paragraph(f"<b>Overall ATS estimate{(': ' + _t(label)) if label else ''}</b><br/>"
                               f"{mode_note}", st["p"])]],
                   colWidths=[42 * mm, width - 42 * mm])
    banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff7d1")),
                                ("LINEBEFORE", (0, 0), (0, 0), 4, _score_colour(score)),
                                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 12),
                                ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    story += [banner, Spacer(1, 4)]

    # --- category table
    w = ev.weights or {}
    rows = [[Paragraph("<b>Category</b>", st["cell"]), Paragraph("<b>Weight</b>", st["cell"]), Paragraph("<b>Score</b>", st["cell"])]]
    cats = [("Keyword coverage", ev.keyword_score, w.get("keyword_coverage", .4)),
            ("Section completeness", ev.section_score, w.get("section_completeness", .25)),
            ("Formatting & parsing", ev.format_score, w.get("formatting", .15)),
            ("Skills & experience", ev.skills_score, w.get("skills_experience", .2))]
    for name, value, weight in cats:
        value = float(value or 0)
        rows.append([Paragraph(_t(name), st["cell"]), Paragraph(f"{weight * 100:.0f}%", st["cell"]),
                     Paragraph(f'<font color="{_score_colour(value).hexval().replace("0x", "#")}"><b>{value:.1f}</b></font> / 100', st["cell"])])
    table = Table(rows, colWidths=[width * .55, width * .2, width * .25])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f4f2e8")),
                               ("LINEBELOW", (0, 0), (-1, -1), .5, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                               ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    cosine_line = (f"TF-IDF cosine similarity: {float(ev.cosine_similarity or 0):.3f}"
                   if ev.job_description else
                   "TF-IDF cosine similarity: n/a (no job description provided)")
    story += [Paragraph("Score breakdown", st["h2"]), table,
              Paragraph(cosine_line, st["small"])]

    # --- explanation
    if ev.explanation:
        story.append(Paragraph("Why this score", st["h2"]))
        story += [Paragraph(_t(e), st["li"], bulletText="-") for e in ev.explanation]

    # --- keywords
    story.append(Paragraph("Keywords", st["h2"]))
    story += [Paragraph("<b>Matched:</b> " + (_t(", ".join(ev.matched_keywords or [])) or "none"), st["p"]), Spacer(1, 3),
              Paragraph("<b>Missing:</b> " + (_t(", ".join(ev.missing_keywords or [])) or "none"), st["p"])]

    # --- skill gap
    gap = getattr(ev, "skill_gap", None)
    if gap:
        story.append(Paragraph("Skill gap", st["h2"]))
        if gap.coverage_pct is not None:
            story.append(Paragraph(f"Coverage {gap.coverage_pct:.0f}% &nbsp;|&nbsp; Gap {gap.gap_pct:.0f}%", st["p"]))
        elif gap.message:
            story.append(Paragraph(_t(gap.message), st["p"]))
        missing = [it for it in gap.items if it.status != "matched"]
        if missing:
            rows = [[Paragraph(f"<b>{h}</b>", st["cell"]) for h in ("Skill", "Status", "Priority", "What to learn")]]
            for it in missing:
                rows.append([Paragraph(_t(it.skill), st["cell"]), Paragraph(_t(it.status), st["cell"]),
                             Paragraph(_t(it.priority or "-"), st["cell"]), Paragraph(_t(it.learning_topic or ""), st["cell"])])
            t = Table(rows, colWidths=[width * .2, width * .13, width * .13, width * .54], repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f4f2e8")),
                                   ("LINEBELOW", (0, 0), (-1, -1), .5, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
            story += [Spacer(1, 4), t]

    # --- suggestions
    if ev.suggestions:
        story += [Paragraph("Improvement suggestions", st["h2"]),
                  Paragraph("Verify every suggestion before using it. Never add skills you do not actually have.", st["small"]),
                  Spacer(1, 4)]
        for s in ev.suggestions:
            block = [Paragraph(f"<b>{_t(s.title)}</b>" + (" <font color='#6b6d76'>[AI]</font>" if s.is_ai else ""), st["p"])]
            if s.detail:
                block.append(Paragraph(_t(s.detail), st["small"]))
            if s.original_text:
                block.append(Paragraph(f"<b>Original:</b> {_t(s.original_text)}", st["small"]))
            if s.suggested_text:
                block.append(Paragraph(f"<b>Suggested:</b> {_t(s.suggested_text)}", st["small"]))
            block.append(Spacer(1, 6))
            story.append(KeepTogether(block))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()
