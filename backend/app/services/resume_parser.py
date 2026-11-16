"""Resume text extraction (PDF / DOCX) and structured information extraction."""
import re
import zipfile
from collections import Counter

from .skill_analyzer import extract_skills, flat_skills
from .skills_data import SOFT
from .skill_analyzer import SKILLS
from .text_utils import content_words, normalize_text


class ResumeParseError(Exception):
    """Raised with a user-friendly message when a resume cannot be read."""


# ----------------------------------------------------------------- file validation
def validate_upload_bytes(data, extension):
    """Cheap content checks before parsing. `extension` is 'pdf' or 'docx'."""
    if not data:
        raise ResumeParseError("The uploaded file is empty.")
    if extension == "pdf" and not data[:5].startswith(b"%PDF"):
        raise ResumeParseError("This file is not a valid PDF document.")
    if extension == "docx" and not data[:2] == b"PK":
        raise ResumeParseError("This file is not a valid DOCX document.")


# ------------------------------------------------------------------ text extraction
def extract_text(path, extension, ocr=None):
    """Return the resume text. `ocr` is an optional options dict (see app/services/ocr.py); without it, scanned PDFs are rejected."""
    return extract_text_meta(path, extension, ocr)[0]


def extract_text_meta(path, extension, ocr=None):
    """Like extract_text but returns (text, meta). meta['ocr_used'] is True when the text came from OCR."""
    if extension == "pdf":
        text, used_ocr = _extract_pdf(path, ocr)
        return text, {"ocr_used": used_ocr}
    if extension == "docx":
        return _extract_docx(path), {"ocr_used": False}
    raise ResumeParseError("Unsupported file type. Please upload a PDF or DOCX resume.")


_SCANNED_MSG = ("No readable text was found in this PDF. It looks like a scanned image. "
                "OCR is not supported in this version - please upload a text-based PDF or a DOCX file.")


def _extract_pdf(path, ocr=None):
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:  # pragma: no cover
        raise ResumeParseError("PDF support is not installed (PyMuPDF). Run: pip install PyMuPDF") from exc
    try:
        with fitz.open(path) as doc:
            if doc.needs_pass:
                raise ResumeParseError("This PDF is password protected. Please upload an unprotected copy.")
            pages = [page.get_text("text") for page in doc]
    except ResumeParseError:
        raise
    except Exception as exc:
        raise ResumeParseError("The PDF could not be read. It may be corrupted.") from exc
    text = normalize_text("\n".join(pages))
    if len(text) >= 50:
        return text, False

    # Almost no text layer: this is probably a scanned / image-only PDF.
    if not (ocr and ocr.get("enabled")):
        raise ResumeParseError(_SCANNED_MSG)
    from . import ocr as ocr_service
    ok, reason = ocr_service.ocr_status(ocr.get("cmd"))
    if not ok:
        raise ResumeParseError("This PDF looks like a scanned image and OCR is not available on this computer. " + reason +
                               " You can also upload a text-based PDF or a DOCX file instead.")
    try:
        ocr_text = normalize_text(ocr_service.ocr_pdf(path, max_pages=ocr.get("max_pages", 4), dpi=ocr.get("dpi", 200),
                                                      lang=ocr.get("lang", "eng"), cmd=ocr.get("cmd")))
    except ocr_service.OCRError as exc:
        raise ResumeParseError(f"OCR failed while reading this scanned PDF: {exc}") from exc
    if len(ocr_text) < 50:
        raise ResumeParseError("OCR ran on this scanned PDF but could not read enough text. Try a clearer scan "
                               "(at least 200 DPI, straight and well lit) or upload a DOCX file.")
    return ocr_text, True


def _extract_docx(path):
    try:
        import docx
    except ImportError as exc:  # pragma: no cover
        raise ResumeParseError("DOCX support is not installed (python-docx).") from exc
    try:
        document = docx.Document(path)
    except (zipfile.BadZipFile, KeyError, ValueError) as exc:
        raise ResumeParseError("The DOCX file could not be read. It may be corrupted.") from exc
    except Exception as exc:
        raise ResumeParseError("The DOCX file could not be read.") from exc
    lines = [p.text for p in document.paragraphs]
    for table in document.tables:  # resumes often put skills in tables
        for row in table.rows:
            lines.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
    text = normalize_text("\n".join(lines))
    if len(text) < 50:
        raise ResumeParseError("No readable text was found in this DOCX file.")
    return text


# -------------------------------------------------------------- information extraction
SECTION_ALIASES = {
    "summary": ["summary", "professional summary", "career objective", "objective", "profile", "about me", "career summary"],
    "education": ["education", "academic background", "academic qualifications", "academics", "educational qualification", "qualifications"],
    "experience": ["experience", "work experience", "professional experience", "employment history", "internship", "internships",
                   "work history", "employment", "internship experience"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "project work", "major projects"],
    "skills": ["skills", "technical skills", "key skills", "core competencies", "skills and abilities", "technologies", "tech stack",
               "technical proficiency", "skills summary"],
    "certifications": ["certifications", "certificates", "licenses", "courses", "certification", "training", "achievements and certifications"],
    "achievements": ["achievements", "awards", "honors", "accomplishments", "awards and achievements"],
    "interests": ["interests", "hobbies", "extracurricular", "extracurricular activities", "activities"],
    # Not shown anywhere, but these headings END the previous section so their lines do not leak into it.
    "other": ["declaration", "languages", "language skills", "references", "personal details", "personal information",
              "personal profile", "hobbies and interests", "strengths", "volunteering", "publications"],
}
_HEADING_LOOKUP = {alias: sec for sec, aliases in SECTION_ALIASES.items() for alias in aliases}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4,5}(?!\d)")
BULLET_RE = re.compile(r"^\s*[•\-\*▪●◦–]\s+")
ACTION_VERBS = set("""
developed built designed implemented created led managed analysed analyzed optimised optimized improved reduced increased
delivered deployed automated engineered integrated launched tested maintained wrote architected collaborated trained
migrated configured resolved achieved established organised organized coordinated researched presented mentored
""".split())


_ALIAS_WORDS = {w for aliases in SECTION_ALIASES.values() for a in aliases for w in a.split()}
# Words that may appear in a heading next to a known one, e.g. "Education Details", "Skills & Tools".
_HEADING_FILLER = _ALIAS_WORDS | {"details", "detail", "information", "of", "tools", "technologies", "technology", "tech",
                                  "relevant", "key", "professional", "academic", "technical", "additional", "history",
                                  "background", "undertaken", "and"}
_CONNECTORS = {"and", "of", "for", "&"}


def _looks_like_heading(line):
    """Headings are written in Title Case or UPPER CASE ('Education Details'), not as a sentence."""
    words = re.findall(r"[A-Za-z&]+", line)
    return bool(words) and all(w[0].isupper() or w.lower() in _CONNECTORS for w in words)


def _heading_of(line):
    clean = re.sub(r"[^a-zA-Z& ]", " ", line)
    clean = re.sub(r"\s+", " ", clean).strip().lower().replace("&", "and")
    if not clean or len(clean) > 40:
        return None
    if clean in _HEADING_LOOKUP:                       # exact heading: "Education", "Technical Skills" ...
        return _HEADING_LOOKUP[clean]
    # Variants such as "Education Details", "Skills & Tools", "Certifications & Achievements",
    # "Work Experience / Internships". Every word must belong to a heading vocabulary, so job titles such as
    # "Software Engineering Internship" or sentences are NOT mistaken for headings.
    words = clean.split()
    if len(words) > 5 or not _looks_like_heading(line) or not all(w in _HEADING_FILLER for w in words):
        return None
    best = None                                        # earliest alias in the line wins; longer alias wins a tie
    for alias, sec in _HEADING_LOOKUP.items():
        m = re.search(rf"\b{re.escape(alias)}\b", clean)
        if m and (best is None or (m.start(), -len(alias)) < best[0]):
            best = ((m.start(), -len(alias)), sec)
    return best[1] if best else None


def split_sections(text):
    sections, current, buffer, preamble = {}, None, [], []
    for line in text.split("\n"):
        heading = _heading_of(line) if len(line.split()) <= 6 else None
        if heading:
            if current:
                sections[current] = "\n".join(buffer).strip()
            current, buffer = heading, []
            if current in sections:  # repeated heading: keep appending
                buffer = [sections[current]]
        elif current:
            buffer.append(line)
        else:
            preamble.append(line)
    if current:
        sections[current] = "\n".join(buffer).strip()
    return {k: v for k, v in sections.items() if v and k != "other"}, "\n".join(preamble)


def _lines(block, limit=12):
    out = []
    for ln in (block or "").split("\n"):
        ln = BULLET_RE.sub("", ln).strip()
        if len(ln) > 3:
            out.append(ln)
    return out[:limit]


def detect_name(preamble, text):
    for line in (preamble or text).split("\n")[:6]:
        line = line.strip()
        if not line or EMAIL_RE.search(line) or re.search(r"\d", line) or "http" in line.lower():
            continue
        words = line.split()
        if 1 < len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.'\-]+", w) for w in words) and not _heading_of(line):
            return line.title() if line.isupper() else line
    return None


def detect_phone(text):
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group())
        if 10 <= len(digits) <= 13:
            return m.group().strip()
    return None


def extract_bullets(text):
    return [BULLET_RE.sub("", ln).strip() for ln in text.split("\n") if BULLET_RE.match(ln) and len(ln.split()) >= 3]


def _project_titles(block):
    titles = []
    for ln in (block or "").split("\n"):
        ln = ln.strip()
        if ln and not BULLET_RE.match(ln) and len(ln.split()) <= 12 and not ln.endswith("."):
            titles.append(re.split(r"\s[\-–|:]\s", ln)[0].strip())
    return titles[:6]


def top_keywords(text, exclude=(), limit=20):
    skip = {"email", "phone", "linkedin", "github", "com", "summary", "education", "skills", "projects", "experience",
            "certifications"} | {w.lower() for w in exclude}
    words = [w for w in content_words(text) if not w.isdigit() and "." not in w and w not in skip]
    return [w for w, _ in Counter(words).most_common(limit)]


def format_checks(text, info, sections):
    """Parsing / formatting checks used by the ATS formatting score (max 100 points)."""
    words = len(text.split())
    bullets = extract_bullets(text)
    non_ascii = sum(1 for ch in text if ord(ch) > 127 and ch != "•") / max(len(text), 1)
    checks = [
        ("Email address found", bool(info["email"]), 15, "Add a professional email address in the header."),
        ("Phone number found", bool(info["phone"]), 10, "Add a phone number in the header."),
        ("Length is 250-1000 words", 250 <= words <= 1000, 20,
         "Aim for one to two pages (roughly 250-1000 words)." + (" Your resume looks too short." if words < 250 else " Your resume looks too long.")),
        ("Uses bullet points", len(bullets) >= 4, 20, "Describe projects and experience in short bullet points."),
        ("Has clear standard section headings (3+)", len(sections) >= 3, 20,
         "Use standard headings such as Education, Skills, Projects and Experience so ATS software can find them."),
        ("Text is clean (no garbled symbols)", non_ascii < 0.03, 15, "Remove decorative symbols/icons that parsers cannot read."),
    ]
    return [{"label": l, "passed": bool(p), "points": pts if p else 0, "max": pts, "tip": None if p else tip} for l, p, pts, tip in checks]


def analyze_resume(text):
    """Return a dict of structured information extracted from normalised resume text."""
    sections, preamble = split_sections(text)
    info = {
        "candidate_name": detect_name(preamble, text),
        "email": (EMAIL_RE.search(text).group() if EMAIL_RE.search(text) else None),
        "phone": detect_phone(text),
        "word_count": len(text.split()),
    }
    skills = extract_skills(text)
    soft = [s for s in flat_skills(skills) if SKILLS.get(s, {}).get("category") == SOFT]
    skills_wo_soft = {c: v for c, v in skills.items() if c != SOFT}
    info.update({
        "sections": sections,
        "education": _lines(sections.get("education"), 6),
        "experience": _lines(sections.get("experience"), 12),
        "projects": _project_titles(sections.get("projects")) or _lines(sections.get("projects"), 6),
        "certifications": _lines(sections.get("certifications"), 8),
        "skills": skills_wo_soft,
        "soft_skills": soft,
    })
    name_words = (info["candidate_name"] or "").split()
    info["keywords"] = flat_skills(skills_wo_soft) + [w for w in top_keywords(text, exclude=name_words, limit=15)
                                                      if w.lower() not in {x.lower() for x in flat_skills(skills_wo_soft)}]
    info["format_checks"] = format_checks(text, info, sections)
    return info


def assess_parse_quality(sections, skills, word_count):
    """How well did the parser understand this file? Returns {'level': 'ok'|'weak'|'poor', 'problems': [...]}.

    Used to warn the user (and offer a re-upload) when a file is probably not a resume or was read badly.
    """
    problems = []
    if (word_count or 0) < 100:
        problems.append(f"Very little text was read from the file ({word_count or 0} words).")
    if len(sections or {}) < 2:
        problems.append("Fewer than two standard sections (Education, Skills, Projects, Experience) were found.")
    if not skills:
        problems.append("No technical skills were recognised.")
    if not problems:
        level = "ok"
    elif len(problems) >= 2 or (word_count or 0) < 60:
        level = "poor"
    else:
        level = "weak"
    return {"level": level, "problems": problems}


def experience_indicators(text):
    """Simple indicators used by the ATS 'skills & experience' score."""
    bullets = extract_bullets(text)
    low = text.lower()
    starts_with_verb = sum(1 for b in bullets if b.split()[0].lower().rstrip(",") in ACTION_VERBS)
    quantified = sum(1 for b in bullets if re.search(r"\d", b))
    return {
        "bullets": len(bullets),
        "action_verb_bullets": starts_with_verb,
        "quantified_bullets": quantified,
        "mentions_years": bool(re.search(r"\b\d+\+?\s*(years?|yrs?)\b", low)),
        "has_experience_or_internship": "experience" in low or "intern" in low,
        "has_projects": "project" in low,
    }
