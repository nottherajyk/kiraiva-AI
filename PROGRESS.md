# Kiraiva progress

- [x] M1 — Repo Scaffold & Docker Plumbing
- [x] M2 — Backend DB, Hybrid Extractor, Seed & Tests
- [ ] M3 — Frontend Shell, i18n, Home & Voice Capture/Confirm Flow
- [ ] M4 — Shadow Shelf, Promises, Smart Restock & Voice History
- [ ] M5 — Polish, README & Full Docker E2E Verification

## Next Exact Step

Implement the multilingual mobile shell, dashboard, speech capture, and extract/confirm/save flow in the Vite frontend.

## Milestone notes

Initial workspace inspection found no files, Git metadata, or Docker command on PATH.

### M1

- Created the Git scaffold, ignore rules, environment example, Compose services, FastAPI health route, Vite/Tailwind entry point, Dockerfiles, Nginx proxy, and npm lockfile.
- Verified `npm run build`, FastAPI health HTTP 200 in-process, and the Compose YAML structure. Ran `docker compose up --build`, which is blocked by the missing Docker engine. The installed WSL Ubuntu entry points at a missing virtual disk. Carry the container verification into M5.
- Initialized `main` in the empty workspace. No Git remote is configured.

### M2

- Created `backend/app/{config,database,models,extractor,seed,routes}.py` and `backend/tests/test_extractor.py`. Updated `backend/app/main.py` for app startup and API routing.
- Verified `cd backend; python -m pytest -q` (23 passed). Includes all four demos, locale/date rules, mocked provider grounding and fallback, concurrent idempotency, edit/delete, restock, reset, and SQLite persistence across app startup.
- Live providers are optional and were exercised with mocks. No provider key is configured.
