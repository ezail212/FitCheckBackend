# FitCheckBackend — CLAUDE.md

Python **AWS Lambda** handlers for **FitCheck**, a web app for fitness coaches to manage
students. This repo holds only the backend logic; it is packaged and deployed by the
**FitCheckCDK** sibling repo (via `LAMBDA_PATH` pointing at this repo's `src/`).

**Architecture & design decisions live in `ProjectInfra.md` (in the FitCheckCDK repo).**

## Sibling repos (parent-level under `GitHub/`)
- **FitCheckBackend** (this repo) — Lambda handlers.
- **FitCheckCDK** — CDK infra that deploys this code; also holds `ProjectInfra.md`.
- **FitCheckAssets** — React (Vite) SPA frontend.

## Environment (conda)
```bash
conda env create -f environment.yml   # creates env "FitCheck"
conda activate FitCheck
```
`environment.yml` is the **single** dependency file (local dev/test only): `boto3`, `pytest`,
`moto[dynamodb]`. `boto3` is preinstalled in the Lambda runtime, so nothing here is bundled
into the deployed function — CDK just zips `src/`.

## Layout
- `src/handlers/` — Lambda entrypoints, one module per resource (`students.py`, …).
- `src/common/` — shared helpers:
  - `responses.py` — `json_response(status, body)` / `error(status, msg)` for API Gateway
    proxy responses (handles DynamoDB `Decimal` → JSON numbers).
  - `auth.py` — `coach_id_from_event(event)` reads the Cognito `sub` claim.
- `tests/` — pytest + moto (mocked DynamoDB). `pytest.ini` sets `pythonpath = src`.

## Conventions
- **Every handler is coach-scoped.** Identify the coach via `coach_id_from_event` (the Cognito
  `sub`), and only ever read/write records under that coach's id. A coach must never see another
  coach's data.
- **Lazy AWS clients.** Do not create `boto3` resources/clients at import time — initialize them
  lazily inside a helper (see `students._users_table`). Keeps imports and moto tests clean.
- Handlers return the API Gateway proxy shape (`statusCode`/`headers`/`body`) via `common.responses`.
- `USERS_TABLE` (and future table names) come from Lambda **environment variables** set by CDK.

## Commands
```bash
conda run -n FitCheck python -m pytest -q        # run tests (from repo root)
conda run -n FitCheck ruff check .               # lint (ruff is available if added to env)
```

## Current state
- `handlers/students.py`: `GET`/`POST /students` (create student under coach, list via `byCoach`
  GSI). **5 moto tests passing** in `tests/test_students.py`.

## Next
- `handlers/sessions.py` — session CRUD (planned-then-performed records).
- `handlers/drafts.py` + SQS worker — async LLM draft generation.
- Cognito **post-confirmation** handler — create the coach's own `Users` record on sign-up.