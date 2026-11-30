# Kiraiva

Kiraiva is a voice-first business memory for Indian kirana shopkeepers. It captures what customers asked for, what the shopkeeper promised to set aside, and what to order next. The demo includes Hinglish, हिन्दी, বাংলা, and English.

## Run the demo

Install Docker with Compose v2. Build and start Kiraiva from the repository root.

```sh
docker compose up --build
```

Open [Kiraiva on localhost](http://localhost:3000) or check the [health endpoint](http://localhost:3000/api/v1/health). The first startup seeds the demo automatically. The default health response is `{"status":"ok","extraction_mode":"local_rule_engine"}`. The app works without a login, an inventory catalog, or an API key.

The frontend is the only published service. Data is stored in `./data/kiraiva.db` on the host and survives `docker compose restart` and `docker compose down`. **Demo → Reset demo data** replaces the current records with a fresh demo. Reset keeps its own confirmation step.

### 60-second walkthrough

| Time | Action |
| --- | --- |
| 00–10 s | Choose English in the header for the labels below. On Home, show the local extraction badge and the three live counts. |
| 10–25 s | Tap **Demo → Hinglish multi-intent**. Show the two editable cards for five Maggi requests and Soma Didi’s 2 L milk promise. Save. |
| 25–35 s | Open **Shadow Shelf**. Show 17 active Maggi requests and the priority thresholds. Switch to **Never carried** to show the opportunity list. |
| 35–45 s | Open **Promises → Upcoming**. Prepare a WhatsApp draft for Soma Didi and show the copy control. A shopkeeper decides when to share the message. |
| 45–55 s | Open **Restock**, check the Maggi quantity and unit, and generate the wholesaler order. Show the separate **Mark order as sent** control. |
| 55–60 s | Open **Voice History** to show the saved transcript and both linked actions. |

The other demo buttons cover a Bengali note with a reservation, a product the shop has never carried, and a substitute purchase with tentative interest. Each runs through the same extraction API as a typed or dictated note. Speak starts recording only after the shopkeeper taps the recording button. Browser speech recognition availability and service connectivity vary, and the typed-note workflow stays available. [Web Speech recognition documentation](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition)

## How it works

- **Frontend** uses Vite, React, TypeScript, Tailwind, and Nginx. Compose publishes Nginx on port 3000. Nginx serves the SPA and proxies `/api/` to FastAPI on internal port 8000.
- **Backend** uses FastAPI and SQLite. Extraction produces editable preview cards. Confirming a note writes the transcript and linked actions in a single transaction. Repeating the same client note ID returns the saved note.
- **Shadow Shelf** tracks customer requests separately from spoken quantities. A restock closes the active demand cycle while keeping the historical count. New requests start the next cycle. Filter windows cover today, the past 7 days, or the past 30 days in the shop’s time zone.
- **Promise Memory** records customer name, product, quantity when spoken, due date, and optional times. It suggests a 07:00 reminder for review. The promise and order screens prepare editable WhatsApp drafts, and the separate sent confirmation timestamps the order.
- **Extraction** uses multilingual rules for quantities, customer counts, aliases, statuses and dates. With a configured provider, the backend can also classify clauses with verbatim evidence. Provider failures fall back to the local parser. Dates default to Asia/Kolkata.

## Environment

Compose supplies all defaults. To set optional values, copy [`.env.example`](.env.example) to `.env` in the repository root, then rebuild or recreate the services. Keep keys in that local file or in the backend environment.

| Variable | Default | Behavior |
| --- | --- | --- |
| `LLM_PROVIDER` | `auto` | Use Gemini first if configured, then OpenAI if configured and needed. Set `local` to force rules or `gemini` / `openai` to select one provider. |
| `GEMINI_API_KEY` | Empty | Optional backend key for Gemini. |
| `OPENAI_API_KEY` | Empty | Optional backend key for OpenAI. |
| `DATABASE_URL` | `sqlite:////app/data/kiraiva.db` in Compose | SQLite file path. A direct local run defaults to `data/kiraiva.db` in the checkout. |
| `TZ` | `Asia/Kolkata` | IANA time zone used by the backend for dates and timestamps. |

Live extraction sends the transcript to the configured provider. The backend holds provider credentials, and the browser uses the same-origin Kiraiva API. Check the mode returned with each extraction for the mode that handled that note. [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output) · [OpenAI Chat Completions](https://platform.openai.com/docs/api-reference/chat/create)

## API

Every path below is under `/api/v1`. With the backend running directly, FastAPI documents request schemas at [localhost:8000/docs](http://127.0.0.1:8000/docs).

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check service health and configured extraction mode. |
| GET | `/dashboard` | Load counts, insights, and preview cards. |
| POST | `/notes/extract` | Preview intents and clarifications from a client note ID, transcript, and language. |
| POST | `/notes/commit` | Confirm the note and its reviewed intents. The client note ID is the idempotency key. |
| GET | `/notes` | List notes newest first with linked actions. |
| PATCH, DELETE | `/notes/{id}` | Replace a note and its intents, or remove it and its linked records. |
| GET | `/shadow-shelf` | Filter by `search`, `reason`, and `timeframe` (`all`, `today`, `week`, or `month`). |
| POST | `/shadow-shelf/{id}/restock-toggle` | Add or remove active demand from the order list. |
| POST | `/shadow-shelf/{id}/mark-restocked` | Close the active cycle. |
| GET | `/promises` | Filter by `group` (`due_today`, `upcoming`, `overdue`, or `completed`). |
| PATCH | `/promises/{id}` | Update status, due date, reminder time, quantity, or unit. |
| GET | `/restock` | List order items, linked promises, and order status. |
| PATCH | `/restock/{id}` | Update order quantity, unit, or selection. |
| POST | `/restock/confirm-sent` | Confirm selected draft items as sent, with a timestamp. |
| POST | `/demo/reset` | Replace current records with the demo seed. |

## Develop and verify

Use Python 3.12+ and Node 24. Run the backend and frontend in separate terminals.

```sh
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```sh
cd frontend
npm ci
npm run dev
```

Open the Vite URL printed by `npm run dev`. Vite development and preview both proxy the API to the local FastAPI process. Run the backend tests and frontend build before handing off.

```sh
# Terminal at the repository root
cd backend
python -m pip install pytest httpx
python -m pytest -q
```

```sh
# Terminal at the repository root
cd frontend
npm run build
```

For a container persistence check, run `docker compose up --build -d`, save a distinctive test note through the app, then run `docker compose restart`. Reopen Voice History and verify the note and its linked records are still present. Run `docker compose ps` to check the two services and `git status --short` to check the worktree.

Read [`PROGRESS.md`](PROGRESS.md) before editing. It records the verified checkpoints and the exact next step for the next contributor.
