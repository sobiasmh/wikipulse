# WikiPulse

A live dashboard of what Wikipedia and its sister sites are editing right now. It shows edits per minute, the most-edited pages, a live feed, a short AI summary, and edits that might be vandalism.

![The WikiPulse dashboard on the live stream](docs/dashboard.png)

*A real run on the live stream. Usernames are blurred in this picture only.*

The backend is Python and FastAPI. The dashboard is React and TypeScript. Both are built from the supplied `stream_client.py` and `LiveFeed.tsx`; the first commit has those files unchanged, so the history shows every fix.

## Run it

You need Python 3.12 or newer, and Node 22.12 or newer (22 or 24). An AI key is optional.

These commands are for the Windows Command Prompt, where I built and ran the app. I have not run it on macOS or Linux. There, use `cp` instead of `copy`, `python3` to create the environment, and `.venv/bin/python` instead of `.venv\Scripts\python`.

**1. Get the code and create the settings file**

```
git clone https://github.com/sobiasmh/wikipulse.git
cd wikipulse
copy .env.example .env
```

**2. Start the backend**

```
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --env-file ../.env --timeout-graceful-shutdown 3
```

**3. Start the dashboard in a second terminal**, from the `wikipulse` folder

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Edits appear straight away, and the first summary takes about a minute.

### Live or replay

The app reads the live stream by default. To play the supplied recording instead, change `.env` and restart the backend:

```
STREAM_MODE=replay
REPLAY_SPEED=5
```

The recording covers 12 minutes, so it takes about 2.5 minutes at this speed, then starts again. It contains no edits that the vandalism rules flag, so use live mode to see that panel working.

### With or without an AI key

Without a key, everything runs, but the summary is sample text and suspicious edits are marked "Not checked by the AI".

For real AI answers, create a free key at https://aistudio.google.com/api-keys, set `GEMINI_API_KEY` in `.env`, and restart the backend. No payment is needed. `.env` is ignored by Git.

### Tests

```
cd backend
.venv\Scripts\python -m pytest

cd frontend
npm test
npm run lint
npm run build
```

There are 204 backend tests and 73 frontend tests. None of them needs a network or a key.

http://localhost:8000/health shows the stream's status, the last event time, the number of open dashboards, and how many events were skipped and why.

## How it works

```
Wikimedia stream ─┐
                  ├─> clean events ─> rolling statistics ─> WebSocket ─> dashboard
recorded file ────┘         │                  │                ^
                            v                  v                │
                     vandalism rules ──> AI review        AI summary
                            └──────────────────┴────────────────┘
```

| Backend file (`backend/app/`) | Job |
|---|---|
| `stream_client.py` | Reads the live stream or the recording |
| `events.py` | Turns a raw line into a clean edit, or says why it was skipped |
| `stats.py`, `clock.py` | Edits per minute and top pages, using the stream's own time |
| `pipeline.py` | Connects the parts and batches updates |
| `broadcast.py` | Gives each browser its own limited queue |
| `vandalism.py`, `review.py` | Rules first, then the AI's second opinion |
| `summary.py`, `ai.py` | The summary, and the connection to Gemini or a fake AI |

The frontend has three layers. `domain/` holds the data types and plain functions, `data/` the WebSocket and message checks, and `presentation/` the React components and hooks.

## Decisions

**Statistics**
- Edits per minute counts unique `edit` and `new` events whose own time falls in the last 60 seconds. Log and category events are not edits.
- Late events count at the time they happened, not when they arrived.
- The top 10 covers five minutes and groups by wiki and title, because the same title can exist on many wikis. Ties keep a fixed order, so rows do not jump around.
- The dashboard can also show Wikipedia articles only. On the live stream, the full list is mostly Wikidata item numbers and image files.
- Bots count in the statistics. They are marked in the feed and can be hidden there.
- The wiki filter changes the feed only, and the dashboard says so.

**Streaming**
- Time comes from the newest edit, not the computer's clock. The same code therefore works for live data and an old recording.
- Lost connections retry with growing, slightly random waits, and ask Wikimedia to continue from the last event.
- Edits are sent in batches four times a second, so a burst does not flood the browser.
- A browser that falls too far behind is disconnected. It then reconnects and gets a fresh snapshot, and nobody else is slowed down.

**AI**
- I chose Gemini Flash-Lite because it has a free tier. The rest of the code only knows a small `AiProvider` interface, so changing provider means adding one class.
- The summary gets only the names and edit counts of the busiest articles, not raw edits. It gives no numbers, because they would soon disagree with the live ones beside it. The stream does not say *why* a page is busy, so the AI is told never to give a reason.
- Simple rules check every edit, and only suspicious ones go to the AI. This saves calls and keeps flags working when the AI is down.
- The AI can clear a weak sign, such as rude words in a comment. It can never clear a strong one, such as an emptied page: if the AI thinks that edit is fine, it stays in a calmer style below the others.
- A run of quick edits by one person to one page gets one flag with an updated count, so a busy editor cannot fill the panel.
- AI calls run separately from the stream, with a time limit, one retry, and limits per minute and per day. They happen only while a dashboard is open.

**Untrusted text**
- Strangers write the titles, usernames and comments, and the sample data includes attempts to give the AI orders. This text is sent separately from my instructions. Answers must match a fixed format, unknown edit IDs are ignored, and lengths are capped.
- React shows all text as plain text, and only `http` and `https` links are allowed.

## Assumptions

- "Edits" means all Wikimedia sites in the stream, not only Wikipedia.
- One person or a small team uses the dashboard, so one server process is enough.
- Losing the statistics on a restart is acceptable, because they only cover five minutes.

## Known limits

- **Possible vandalism is only a hint.** The stream gives an edit's size and comment, not the changed text. Neither the rules nor the AI has seen what was written.
- **The rules raise false alarms.** In one live run, seven quick category changes to one image were flagged, though they looked like ordinary tidying. The rude-word list is English only.
- **The AI can make mistakes.** In one live run, it misspelled a Marathi page title by using one letter from another alphabet. The top pages list comes straight from the data, so it has the correct spelling.
- **A hidden order could still sway the AI** about other weak signs in the same batch. Strong signs always stay.
- **The free AI quota can run out.** The app makes up to two calls a minute, so the default 450 calls last about 3 hours 45 minutes of viewing a day. After that, flags still appear and the summary is marked as unavailable. The count restarts if the backend restarts.
- **Google may use free-tier requests to improve its products.** The app only sends public Wikimedia data.
- **Everything is in memory in one process.** There is no history, and running several copies would give each its own statistics.
- **Phones do not show the icons' hover text**, though screen readers can still read it.

## With more time

1. Fetch the changed text for suspicious edits, so the rules and the AI can judge what was really written. This would improve the vandalism panel the most.
2. Measure the rules against edits that Wikipedia's editors later reverted, then tune them.
3. Have the AI return page numbers from the list instead of titles, and fill in the titles in code, so it cannot misspell them.
4. Add an end-to-end browser test and run all tests automatically on each push.
5. Package the app with Docker and deploy a demo.
6. Move the shared state to something like Redis, so several servers can run at once.
