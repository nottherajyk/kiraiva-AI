# Kiraiva progress

- [x] M1 — Repo Scaffold & Docker Plumbing
- [x] M2 — Backend DB, Hybrid Extractor, Seed & Tests
- [x] M3 — Frontend Shell, i18n, Home & Voice Capture/Confirm Flow
- [x] M4 — Shadow Shelf, Promises, Smart Restock & Voice History
- [ ] M5 — Polish, README & Full Docker E2E Verification

## Next Exact Step

Write the runbook and demo script, then verify browser flows and SQLite persistence using Compose or the closest available local runtime.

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

### M3

- Created `frontend/src/App.tsx`, `types.ts`, `api/{client,useResource}.ts`, `i18n/strings.ts`, `pages/HomePage.tsx`, and the shell, dialog, resource, demo, microphone, and review components. Updated `main.tsx` and `styles.css`.
- Verified `cd frontend; npm run build`, including the TypeScript check. Demo buttons call the real extraction endpoint. Recording starts only from the dedicated button and typed notes remain available without speech recognition.

### M4

- Created `pages/{ShadowShelfPage,PromisesPage,RestockPage,HistoryPage}.tsx` and `components/WhatsAppModal.tsx` under `frontend/src/`. Wired navigation, history edits, shared refresh state, styles, and localized labels in the app shell.
- Verified `cd frontend; npm run build`. Order generation checks the selected quantities and units. Opening a WhatsApp draft requires an explicit click and sending confirmation is a separate record update.
