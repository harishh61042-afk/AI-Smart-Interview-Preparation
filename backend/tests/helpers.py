"""Small helpers used by the route tests."""
import io

from tests.sample_data import JD_TEXT, RESUME_TEXT

PASSWORD = "Passw0rd123"


def register(client, name="Test User", email="test@example.com", password=PASSWORD, follow=True):
    return client.post("/register", data={"name": name, "email": email, "password": password, "confirm": password},
                       follow_redirects=follow)


def login(client, email="test@example.com", password=PASSWORD, follow=True):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=follow)


def logout(client):
    return client.post("/logout", follow_redirects=True)


def make_docx(text=RESUME_TEXT):
    from docx import Document
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_pdf(text=RESUME_TEXT):
    import fitz  # PyMuPDF
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_textbox(fitz.Rect(40, 40, 570, 800), text, fontsize=10)
    data = pdf.tobytes()
    pdf.close()
    return data


def upload(client, data=None, filename="my resume.docx"):
    data = make_docx() if data is None else data
    return client.post("/resume/upload", data={"resume": (io.BytesIO(data), filename)},
                       content_type="multipart/form-data", follow_redirects=False)


def upload_resume(client):
    """Upload the sample DOCX and return the new Resume id."""
    from app.models import Resume
    upload(client)
    return Resume.query.order_by(Resume.id.desc()).first().id


def evaluate(client, resume_id, title="Python Developer", jd=JD_TEXT, company="Example Corp"):
    return client.post(f"/resume/{resume_id}/evaluate", data={"job_title": title, "company": company, "job_description": jd},
                       follow_redirects=False)


def full_analysis(client):
    """Register-less helper: upload + evaluate, return (resume_id, evaluation)."""
    from app.models import ATSEvaluation
    rid = upload_resume(client)
    evaluate(client, rid)
    return rid, ATSEvaluation.query.order_by(ATSEvaluation.id.desc()).first()


def start_interview(client, role="Python Developer", itype="technical", difficulty="intermediate", n=10, topics="SQL", resume_id=0, fmt="mcq"):
    """Start an interview (fmt: mcq = multiple choice only, auto = smart mix with written answers, written) through the real form and return the new InterviewSession (or None)."""
    from app.models import InterviewSession
    before = InterviewSession.query.count()
    client.post("/interview/", data={"job_role": role, "interview_type": itype, "difficulty": difficulty,
                                     "num_questions": n, "topics": topics, "resume_id": resume_id, "answer_format": fmt})
    if InterviewSession.query.count() == before:
        return None
    return InterviewSession.query.order_by(InterviewSession.id.desc()).first()


def answer(client, session_id, position, choice, **extra):
    """Submit one multiple-choice answer exactly like the browser does (only the option position is sent)."""
    return client.post(f"/interview/{session_id}/answer/{position}", data={"choice": choice, **extra}, follow_redirects=False)


def answer_all(client, session, correct_positions, skip_positions=()):
    """Answer every question: correct for the positions listed, deliberately wrong for the rest, nothing for skipped ones."""
    for q in session.questions:
        if q.position in skip_positions:
            continue
        pick = q.correct_index if q.position in correct_positions else (q.correct_index + 1) % 4
        answer(client, session.id, q.position, pick)


def answer_written(client, session_id, position, text, **extra):
    """Submit a written (typed or spoken) answer exactly like the browser does."""
    return client.post(f"/interview/{session_id}/answer/{position}", data={"answer": text, **extra}, follow_redirects=False)
