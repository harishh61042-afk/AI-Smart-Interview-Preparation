# API and external service configuration

## Adzuna job search (optional)

1. Register for an Adzuna application and obtain an app ID and key.
2. Set `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, and `ADZUNA_COUNTRY` in `backend/.env` (default `in`). `JOB_API_TIMEOUT_SECONDS` controls the bounded network timeout.
3. Restart SmartPrep. When credentials are absent, the job page reports that live search is unavailable; it does not display fabricated listings.

Search terms and country are sent to Adzuna when a user explicitly searches. Each displayed result includes Adzuna attribution. Confirm the current Adzuna terms for the intended deployment; broader or commercial use may require a separate agreement.

## AI interview feedback (optional)

See `AI_PROVIDER`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, and `AI_MODEL` in `backend/.env.example`. Local mode is the default. External AI is used only when configured and opted into in the user's session/profile flow.

## GitHub portfolio review

No token is required; the integration reads public REST API endpoints with a short timeout and a bounded number of requests. A username and request metadata are sent to GitHub after the user submits the form. Unauthenticated rate limits apply. Do not add private repository access without an explicit consent, token-storage and authorization design.

## Coding execution

No Judge0 endpoint is configured or called by this application. Do not point the app at an arbitrary public runner. A future integration should use an operator-controlled trusted instance, authentication, resource limits, network isolation and strict input/output handling.
