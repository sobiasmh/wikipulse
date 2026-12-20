# WikiPulse: project guide

A take-home assessment for a Full-Stack Engineer role (Python and React). I (Sobia) must explain every line in an interview and demo the app live. About 6 hours of work in total. Simple, correct, explainable code beats clever code.

## How to work with me

1. Work through the stages below **one at a time**. At the end of each stage, stop and wait for my go-ahead.
2. Before coding a stage, give a short plan and any decision I should make.
3. After each stage: run the tests, show the real result, explain the code in plain English, and give me 2-3 questions an interviewer might ask about it.
4. Suggest a commit message at each logical step. I review the diff, then commit. Never squash or rewrite history, and never push without asking.
5. Never read, print or commit `.env` or an API key.
6. Do not add libraries, features or files beyond this guide without asking.
7. Never claim something works unless you ran it. If you could not test it, say so.
8. `AI_LOG.md` must be truthful. Remind me to log real moments as they happen. Never invent an example.

## What the brief requires

- Python backend (FastAPI) that reads the live stream, keeps rolling statistics and pushes updates to the browser.
- React + TypeScript dashboard: edits per minute, top 10 most-edited pages in the last 5 minutes, live feed of recent edits, filter by wiki.
- AI pulse summary: short, plain-English summary of what is trending now.
- AI vandalism flag: highlight suspicious edits, with a short reason.
- Built from the supplied `LiveFeed.tsx` and `stream_client.py`.
- Tests for the parts that matter most.
- `README.md`: how to run, decisions, assumptions, what I would do with more time.
- `AI_LOG.md`: 3-5 examples of what I asked, kept, and changed or rejected and why, with at least one time the AI was wrong. Also what I chose not to use AI for.

Optional, only if time remains: Docker, one end-to-end UI test, a deployed demo, Go ingestion.

Live stream: `https://stream.wikimedia.org/v2/stream/recentchange` (Server-Sent Events, no key).

## Structure: one git repo

```
wikipulse/
  CLAUDE.md  README.md  AI_LOG.md  .gitignore  .env.example
  data/sample_events.jsonl
  backend/requirements.txt
  backend/app/        stream_client.py and other modules
  backend/tests/
  frontend/src/       LiveFeed.tsx and other components
```

Suggested backend modules: `events.py` (parse and clean), `stats.py` (rolling windows), `stream_client.py` (live and replay sources), `broadcast.py` (browser connections), `ai.py` (summary and flags), `config.py`, `main.py`. Keep each one small.

## Known problems in the starter code

Verify each one yourself before fixing it.

`stream_client.py`
- `requests` blocks the async event loop, so the server can freeze. Use `httpx.AsyncClient`.
- No reconnect, timeout or HTTP status check.
- Bare `except: pass` hides every error.
- One broken client stops later clients receiving that event and is not removed. A slow client delays everyone.
- The background task is not stored or cancelled on shutdown. `on_event` is deprecated; use `lifespan`.

`LiveFeed.tsx`
- The WebSocket is never closed, so React StrictMode can open two and show duplicates.
- The list grows forever.
- `key={index}` is wrong when adding to the top of a list.
- No reconnect or connection status, uses `any`, unguarded `JSON.parse`, hardcoded URL.

## Awkward cases in sample_events.jsonl (2,000 lines)

| Case | Handling |
|---|---|
| 1 malformed JSON line | Skip and count it; never crash |
| Missing fields: title, user, wiki, comment, bot, length, revision | Safe default if not essential; otherwise drop and count |
| 30 duplicates | Remove by `meta.id`, using a bounded memory of recent IDs |
| 14 timestamps in milliseconds, 3 missing | Convert to seconds, or fall back to `meta.dt` |
| Late events, up to 77 seconds | Count by event time, not arrival order |
| 160 `log` and 77 `categorize` events | Not edits. Only `edit` and `new` count |
| Burst: about 180 to 335 events in one minute | Batch browser updates, rate-limit AI calls |
| 3 comments containing prompt injection | Untrusted data, see AI rules |
| 2 comments containing HTML or script | Let React escape them. Never use `dangerouslySetInnerHTML` |

Also discard live canary events (`meta.domain == "canary"`), and only link to `http` or `https` URLs.

## Default decisions (check them with me, then record them in the README)

- Edits per minute = unique `edit` + `new` events with an event time in the last 60 seconds.
- Top 10 covers the last 5 minutes, grouped by wiki **and** title, with a stable order for ties.
- Bots count in the statistics and are marked in the feed.
- The clock is injectable. Live mode uses real time; replay mode uses the recording's own event time, otherwise the old recording would fall outside the windows.
- All state is in memory in one process. No database. Note this limit in the README.

## Stages

### 0. Setup (20 min)
- I will have put the supplied `starter/` folder and `sample_events.jsonl` in this folder. If they are missing, stop and ask. Do not recreate them.
- `git init` in the root only. Add `.gitignore` (`.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `node_modules/`, `dist/`).
- **First commit: the starter files, unchanged**, and the sample data in `data/`, so my fixes are visible in the history.
- Create the Python virtual environment and the Vite React TypeScript app. There must be no second git repo in `frontend/`.
- `git mv` the starter files to `backend/app/` and `frontend/src/` in the second commit.
- Detect my operating system and use the right commands.

### 1. Events and statistics (1 hr 15)
- Typed, normalised event model, duplicate removal, edits per minute, top 10.
- Pure logic with no network access. Tests for every row in the table above, plus window boundaries and late events.

### 2. Streaming (1 hr)
- Live reader using `httpx`: correct SSE parsing, descriptive `User-Agent` with a contact, status check, timeouts, reconnect with exponential backoff and jitter, resume with `Last-Event-ID`.
- Replay mode from the sample file, chosen by an environment variable, with adjustable speed.
- WebSocket `/ws`: send a snapshot on connect, then small typed messages (`edits`, `stats`, `summary`, `flag`, `status`). Batch edits a few times a second.
- A bounded queue per client, so a slow or broken browser cannot affect others.
- `/health` reports stream status, last event time, clients and dropped-event counts.

### 3. Dashboard (1 hr 15)
- Edits per minute, top 10, live feed, wiki filter, connection status, AI summary, vandalism highlight with its reason.
- Typed messages, socket cleanup, reconnect with backoff, feed capped at about 200, `meta.id` as key.
- Loading, empty and disconnected states. Clean, readable, accessible. Do not rely on colour alone for flags.
- Say clearly in the UI whether the wiki filter affects only the feed or the statistics too.

### 4. AI features (1 hr 15)
- Ask me which provider I have, and check its current documentation for model names and API usage.
- Small provider interface with a fake version for tests and for running without a key.
- **Summary:** every 30-60 seconds, only if the data changed. Send compact statistics, not raw events. The stream does not say *why* a page is trending, so the AI must not invent reasons.
- **Vandalism:** cheap rules first (for example large removals, blanking, suspicious comments, rapid repeat edits), then send only suspicious edits to the AI in small batches. Test the rules with made-up events because the sample has no large edits.
- AI calls run in the background and never hold up the stream. Use timeouts, limited retries, a bounded queue and a call limit per minute.
- If the AI fails, the dashboard keeps working: show the rules' result and mark the AI as unavailable.
- **Prompt injection:** titles, comments and usernames are untrusted data. Separate them from instructions, require structured output, validate it, ignore unknown event IDs, and cap the length of reasons. Never put secrets in prompts. An AI "safe" answer must not erase a strong rule signal. Test with the three sample comments.
- **Honest limit:** the stream has only metadata, not the changed text. Call it "possible vandalism" and explain this in the README. Fetching the diff is a good "with more time" item.

### 5. Finish (55 min)
- Write `README.md`, and help me edit `AI_LOG.md` from my real notes.
- Run all tests, the frontend build and the linter.
- Clone the repo into a new folder and follow the README exactly, in live and replay modes.
- Check that no key is in the files or the git history.
- Prepare a 5-minute demo outline and a list of likely interview questions.

## Start here

Read this file and the starter files. Confirm what you found, tell me anything here you disagree with, then give me your plan for Stage 0 and wait.
