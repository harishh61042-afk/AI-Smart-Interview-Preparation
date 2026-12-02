# System architecture

SmartPrep is a Flask application in `backend/` that renders Jinja templates and static assets from `frontend/`. SQLAlchemy stores account, resume analysis, interview, job bookmark, preparation plan and resume draft records. Uploaded resumes are stored as files under the configured upload directory; parsed text is stored with the resume record until the user deletes it.

External calls are opt-in or feature-triggered: AI calls follow the configured provider and user setting; Adzuna is called only for an explicit job search and configured credentials; GitHub is called only after a submitted portfolio review. Browser speech recognition is provided by the browser. SmartPrep stores answer text, not captured audio.

Feature logic is separated into Flask blueprints (`resume`, `jobs`, `career`, `dashboard`, `interview`) and service modules. Readiness uses `readiness-v1`; preparation plans use `planner-v1`. These methods expose their inputs and do not claim predictive hiring outcomes.

## Data flow

1. Resume upload is validated, parsed and stored under an opaque filename.
2. ATS and skill-gap evaluations compare extracted profile data with the user-provided job description.
3. Career planning and readiness read saved evaluation/interview results.
4. Job search and GitHub review request external public/provider data only when the user invokes those features.
5. Ownership checks scope protected records to the authenticated account.
