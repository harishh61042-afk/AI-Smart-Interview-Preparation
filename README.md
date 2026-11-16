# SmartPrep – AI-Powered Smart Interview Preparation & Resume Evaluation System

Final-year B.Tech project. Flask + MySQL web app with five connected modules and a cream/yellow "glass" dashboard UI.

## Problem & objectives
Candidates rarely know why their resume is rejected or how ready they are for interviews. SmartPrep gives an **explainable ATS estimate**, a **skill-gap analysis**, a **mock interview that mixes multiple-choice and written/spoken answers, with instant feedback**, and a **learning roadmap**, all from the user's own data. It works fully offline (local mode); an OpenAI or Gemini key is optional.

## Modules (one connected workflow)
1. **Authentication & profile** – register/login/logout (Flask-Login, hashed passwords, CSRF, rate limits), profile, password change, account deletion.
2. **Resume & ATS** – PDF/DOCX upload, parsing (name, email, phone, education, experience, projects, skills, certifications), ATS score, suggestions with *original → suggested* bullets, downloadable report, version comparison.
3. **Skill gap** – matched / missing / related skills by category, coverage % and gap %, priority + learning topic + practice idea per missing skill.
4. **Mock interview (multiple choice + written answers)** – pick a role, difficulty and question style; every interview has **at least 10 questions** (default 10, maximum 20). Two kinds of question are mixed:
   * **Multiple choice** – exactly four options (A–D), one correct answer, instant right/wrong result with explanation.
   * **Written answer** (mainly in the **HR & behavioural** interview) – type the answer, or press **🎤 Speak your answer** and talk (the browser's speech recognition fills the box; you can edit it). The answer is evaluated by the **AI provider** (OpenAI/Gemini) – or by a built-in local rubric when no key is set – and you get a score plus feedback on **relevance, completeness and communication**, strengths, weaknesses, how to improve and a sample answer.
   * *Question style* on the setup page: **Smart mix** (HR ≈ 50 % written, Mixed ≈ 30 %, Technical ≈ 20 %), **Multiple choice only**, or **Written/spoken only**.
   A final report shows the score, written-answer averages, strongest/weakest topics and what to revise, with a full question-by-question review.
5. **Career plan** – prioritised skills, practice, projects, certification areas, interview topics, verified resource links, 5-step roadmap, "mark done" with history kept.

Flow: Upload → Parse → ATS → Skill gap → Suggestions → Interview → Answer evaluation → Career plan → History. Each step reads the previous step's saved results.

## Methodology
* **ATS score (0–100)** = 40 % keyword coverage + 25 % section completeness + 15 % formatting/parsing + 20 % skills & experience (weights in `config.py`; every category normalised to 0–100). Keyword category = 70 % keyword coverage + 30 % TF-IDF cosine similarity. It is an *estimate*, never an official ATS result.
* **Skill coverage** = matched required skills ÷ distinct required skills × 100; **gap** = 100 − coverage. No required skills found → a message, no division by zero. "Related" skills (e.g. MySQL vs PostgreSQL) are not counted as matched. Soft skills on the resume count too.
* **Interview score**: **Final Score (%) = marks earned ÷ total questions × 100.** A correct multiple-choice answer earns 1 mark, a wrong or skipped one 0. A written answer earns *its score ÷ 10* of a mark (a 7/10 answer = 0.7). With multiple-choice only this is exactly Correct ÷ Total × 100 (8 of 10 = 80 %). Written-answer score (0–10) = relevance 35 % + completeness 35 % + communication 30 %, **always calculated on the server** (the AI only supplies the three sub-scores, each validated to 0–10). A written answer scoring ≥ 6 counts as "good" in the Correct tile. Unanswered questions earn nothing. Multiple-choice answers are checked against the key stored in the database, so the browser cannot tamper with them. The old rubric evaluator (`answer_evaluator.py`) is reused by the local fallback and keeps interviews from earlier versions readable.

## Tech stack
Flask, Blueprints, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Flask-Limiter, MySQL (PyMySQL), NLTK, scikit-learn (TF-IDF, cosine), PyMuPDF, python-docx, Bootstrap 5, Chart.js, pytest.

## Database (12 tables, `backend/app/models.py`)
`users` → `resumes` → `resume_analyses`; `ats_evaluations` → `skill_gap_analyses` → `skill_gap_items`; `ats_evaluations` → `resume_suggestions`; `interview_sessions` → `interview_questions` → `interview_answers` → `answer_evaluations`; `career_recommendations`. Foreign keys, unique constraints, indexes and created/updated timestamps throughout.
**Interview storage:** `interview_sessions` (role, difficulty, `quiz_format`, status, `correct_count`, `incorrect_count`, `score_pct`, `avg_score`, `created_at` = start, `completed_at`, JSON `report`), `interview_questions` (position, text, topic, difficulty, the four `options`, `correct_index`, `explanation`) and `interview_answers` (`selected_index`, `is_correct`, option text or written answer text, `input_method` typed/voice, `submitted_at`). `interview_questions.kind` is `mcq` or `written`. Each answer also gets an `answer_evaluations` row (MCQ: score 10 or 0; written: score, relevance, completeness, communication, feedback lists) that the career-plan module reads for weak topics.
**Retention policy:** deleting a *resume* removes the file, extracted text and parsed profile but keeps ATS/skill/interview history. Deleting an *account* removes everything owned by that user. Every record is checked against the logged-in user (other users get 404).

## Project layout – frontend and backend are separate
```
smartprep/
├── frontend/                 <- everything the user SEES (no Python)
│   ├── templates/            HTML pages (Jinja2): base.html, interview/session.html, interview/feedback.html ...
│   └── static/
│       ├── css/style.css     theme + interview / microphone styles
│       └── js/main.js, charts.js    buttons, progress bars, microphone (Web Speech API), charts
└── backend/                  <- everything that RUNS on the server (Python + database)
    ├── run.py, config.py, requirements.txt, .env.example, pytest.ini
    ├── app/                  Flask app: routes (auth/, resume/, skills/, interview/, career/, dashboard/),
    │   │                     models.py, forms.py, migrations.py
    │   └── services/         logic: question banks, interview_generator, written_evaluator (AI + local),
    │                         quiz (scoring), ai_provider, ATS, parsers ...
    ├── database/             schema.sql + manual migration scripts
    ├── tests/                pytest tests
    └── uploads/              uploaded resumes (created at run time)
```
Flask is told where the frontend lives in `app/__init__.py` (`template_folder` / `static_folder` point to `../frontend`). Edit the look in `frontend/`, the logic in `backend/`; they meet only through `render_template(...)`.

## Windows setup (PowerShell) – run everything from the `backend` folder
```powershell
cd C:\path\to\smartprep\backend
code ..
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope Process Bypass
pip install -r requirements.txt
# create the database: open database\schema.sql in MySQL Workbench and run it
Copy-Item .env.example .env
notepad .env                              # set FLASK_SECRET_KEY and MYSQL_PASSWORD (MYSQL_DATABASE=smart_interview_db)
flask --app run init-db
python run.py
start http://127.0.0.1:5000
```
**Already have a database from the previous version (v3)?** Keep your data and add the new written-answer columns:
```powershell
flask --app run upgrade-db        # adds only missing columns; safe to run twice; nothing is deleted
```
(Manual alternative in MySQL Workbench: run `database\migration_written.sql` once. Databases older than the multiple-choice update also need `database\migration_mcq.sql` first. Interviews already taken stay readable.)
Tests (in-memory SQLite, never your MySQL data): run `pytest` from the `backend` folder.

## Using the microphone
On a written question press **Speak your answer**; the browser asks for microphone permission the first time. Speak, press the button again to stop, then edit the text if needed and press **Submit answer**. It uses the browser's built-in speech recognition, so it works in **Chrome and Edge** (Chrome sends the audio to Google's speech service; the app itself never stores audio, only the final text). In browsers without it (e.g. Firefox) the button is disabled with a message and typing still works. Open the app at `http://127.0.0.1:5000` (or HTTPS) so the browser allows the microphone.

## AI mode and privacy
Set `AI_PROVIDER=openai` or `gemini`, add the key and optionally `AI_MODEL` in `.env` (defaults: `gpt-4o-mini`, `gemini-1.5-flash`; check your account has access). Keys stay on the server. Names, emails, phone numbers and links are removed before text is sent. Invalid JSON, timeouts, quota or network errors automatically fall back to local mode with a visible note. `AI_PROVIDER=local` keeps all data on your computer.

## Demo for the project review
Register → upload a DOCX/PDF resume → paste a job description → show ATS score, keywords and category chart → skill gaps → suggestions (copy / download) → start a 10-question HR interview (about half written) → answer one written question by typing and one with the microphone, show the relevance / completeness / communication feedback → answer a few multiple-choice questions → finish → report with score, topic accuracy and review → career roadmap, mark an item done, refresh → History and "Compare ATS results" after uploading an improved resume. Use fictional data only.

## Troubleshooting
* *Can't connect to MySQL* – check MySQL is running and `.env` values; `cryptography` is installed for MySQL 8 auth.
* *Tables missing* – run `flask --app run init-db`.
* *`Unknown column ...` (for example `interview_questions.kind` or `users.name`)* – the tables in MySQL are older than the code. Either run `flask --app run upgrade-db`, or (only if the data is disposable) drop and recreate the database and run `init-db`.
* *`Unknown database`* – the name in `.env` (`MYSQL_DATABASE=smart_interview_db`) must match a database that exists; create it with `database\schema.sql` or `CREATE DATABASE smart_interview_db;`.
* *"No readable text" / scanned PDF* – scanned PDFs are read with OCR when Tesseract is installed (see **OCR for scanned PDFs** below); otherwise use a text-based PDF or DOCX.
* *Charts/styles missing* – Bootstrap, Chart.js and the Outfit font load from CDNs, so internet is needed in the browser.
* *Production* – don't use `python run.py`; use a WSGI server (e.g. waitress), HTTPS, `SESSION_COOKIE_SECURE=True`, a strong `FLASK_SECRET_KEY`, and Redis for rate limits.

## OCR for scanned PDFs (optional)
1. `pip install -r requirements.txt` (adds `pytesseract`, `Pillow`, `reportlab`).
2. Install the **Tesseract** program. Windows: download the installer from https://github.com/UB-Mannheim/tesseract/wiki and keep the default folder (`C:\Program Files\Tesseract-OCR`). The app finds it automatically; if not, set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `.env`.
3. Restart `python run.py`. The Upload page tells you whether OCR is ready. Turn it off with `OCR_ENABLED=false`.
Only the first 4 pages (`OCR_MAX_PAGES`) are read. Without Tesseract the app still works; scanned PDFs just get a clear message.

## ATS report downloads
The ATS report page has **Download PDF** (formatted report, built with ReportLab) and a plain `.txt` version.

## Parse check and original-file preview
After every upload the app checks how well the file was read. If it looks like it is not a resume, or little text was found, the analysis page shows a warning with an **Upload a better copy** button. PDFs can also be previewed next to the extracted text, and **View original file** opens the uploaded file (owner only).

## Limitations & future work
OCR needs the Tesseract program installed separately and can make small mistakes on poor scans; heuristic section/name detection; resource links are curated, not live-checked. The built-in question bank has about 130 technical and 15 situational questions across 20 topics, so very long interviews on one role can repeat topics (never the same question twice in one interview); an AI provider can generate fresh questions, but AI-generated answer keys can occasionally be wrong, so they are validated for structure only and the local bank is the reliable default. Roles outside the built-in list get general programming/database/Git questions. Ideas: speech answers, PDF export of interview reports, email reminders, more roles/question banks.
