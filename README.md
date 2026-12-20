# WakeelSaab

WakeelSaab is an educational Indian legal-information and document-simplification assistant. It ingests a local corpus of Indian statutes and Q&A pairs, simplifies uploaded legal documents, explains risks and deadlines in plain language, answers grounded follow-up questions, and generates editable draft templates.

> **Important:** WakeelSaab provides educational legal information only. It is **not** formal legal advice and does **not** create an advocate–client relationship (Section 29, Advocates Act, 1961). Always consult an enrolled advocate before acting on a notice, deadline, or document. State-specific rules (rent control, stamp duty, court fees, police procedure) vary and must be verified locally.

## Production deployment

The included Dockerfile packages the React client, FastAPI API, OCR tools and a prebuilt corpus index into one service. The frontend and API share the same origin.

### Run with Docker

```sh
docker build -t wakeelsaab .
docker run --rm -p 8000:8000 -e PORT=8000 wakeelsaab
```

Open http://localhost:8000. The health endpoint is at /api/health. The first image build can take several minutes while the corpus index is generated.

### Deploy with Render

1. Push this repository to GitHub.
2. In Render, create a Blueprint from the repository using `render.yaml`.
3. Set `GEMINI_API_KEY` in the Render environment if live AI is desired. Leave it empty for retrieval-preview mode.
4. Deploy and check `/api/health` and the home page on the service URL.

The service uses in-memory sessions. Run one instance for consistent session access. Hosting charges depend on the plan selected. The deployment requires the bundled corpus files to be available in the repository. Confirm distribution rights for third-party datasets before publishing them.

## Stack

- **Backend:** Python 3.10+ (FastAPI, Pydantic, httpx, PyMuPDF, NumPy, pytest)
- **Retrieval:** Custom BM25 inverted index over statute PDFs + Q&A chunks; optional Gemini dense embeddings for hybrid retrieval
- **LLM / vision:** Google Gemini REST API (optional). With no API key, the app runs in a grounded **retrieval-preview (mock) mode** so uploads, analysis, chat, drafts, and the law library remain usable.
- **Frontend:** React 19 + Vite + TypeScript + Tailwind CSS v4 + Lucide icons
- **Privacy:** Uploaded files are processed in memory only. Extracted text, chunks, and chat history live in an in-memory session store with a 30-minute TTL and a 1-click wipe.

## Project Layout

```text
wakeelsaab/
├─ backend/
│  ├─ app/
│  │  ├─ main.py              FastAPI app, CORS, lifespan, error handlers
│  │  ├─ config.py            Pydantic settings (.env loading)
│  │  ├─ prompts.py           Guardrails + analysis/chat/draft/vision prompts
│  │  ├─ api/routes.py        /api/* endpoints
│  │  ├─ models/schemas.py    Camel-case API schemas
│  │  ├─ rag/corpus.py        PDF + Q&A ingestion, section-aware chunking
│  │  ├─ rag/index.py         BM25 index, query expansion, hybrid retrieval
│  │  └─ services/            Gemini, document extraction, analysis, chat, drafts, sessions, samples
│  ├─ scripts/build_index.py  CLI index builder
│  ├─ tests/                  pytest coverage
│  └─ data/index/index.pkl    Generated index (rebuilt locally)
├─ client/
│  ├─ src/                    React UI
│  └─ vite.config.ts          Proxies /api to http://localhost:8000
├─ laws and acts pdf and dataset/
│  ├─ *.pdf                   Statute PDFs (English + Hindi)
│  └─ train.jsonl             Q&A corpus (pretty-printed JSON array)
├─ .env.example
└─ AGENTS.md
```

## Quick Start (Windows PowerShell)

### 1. Backend

```powershell
cd A:\wakeelsaab\backend
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\build_index.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

The first index build takes roughly 50–70 seconds and produces `backend/data/index/index.pkl` (about 23,000 chunks with the bundled corpus). The backend loads the index on startup. If the index is missing, it rebuilds automatically when `AUTO_BUILD_INDEX=true`.

### 2. Frontend

In a second terminal:

```powershell
cd A:\wakeelsaab\client
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to `http://localhost:8000`.

### 3. Enable live Gemini AI (optional)

Copy `.env.example` to `.env` at the repository root (or `backend/.env`) and set:

```env
GEMINI_API_KEY=your_key_here
LLM_PROVIDER=auto
```

Without a key the UI shows **Retrieval Preview** mode. With a key and a reachable Gemini API, it shows **Live AI** for analysis/chat/drafts, and Gemini vision handles images and scanned PDF pages.

Optional hybrid retrieval (requires a key):

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\build_index.py --embeddings
```

### 4. Local OCR for images / scanned PDFs without Gemini

Install Tesseract OCR and make sure it is on `PATH` (with `eng` and `hin` language data). The backend uses `pytesseract` when Gemini vision is unavailable. Without either Gemini or Tesseract, image/scanned-PDF uploads return a clear error explaining the options.

## Configuration

All settings are environment variables; see `.env.example` for the full list. Important ones:

| Variable | Default | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | empty | Enables live Gemini AI. Empty = mock/retrieval-preview mode. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Text model for analysis, chat, drafts. |
| `GEMINI_VISION_MODEL` | empty (falls back to `GEMINI_MODEL`) | Vision model for images/scanned PDFs. |
| `LLM_PROVIDER` | `auto` | `auto`, `gemini`, or `mock`. |
| `PORT` | `8000` | FastAPI port. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins. |
| `SESSION_TTL_MINUTES` | `30` | Transient session lifetime. |
| `MAX_UPLOAD_MB` | `15` | Upload size limit. |
| `MAX_PDF_PAGES` | `40` | PDF page limit. |
| `MAX_OCR_PAGES` | `6` | Scanned pages processed via OCR/vision. |
| `MAX_DOC_CHARS` | `60000` | Extracted text truncation limit. |
| `RETRIEVAL_TOP_K` | `6` | Default law-retrieval depth. |

## API Summary

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service status, live/mock mode, corpus stats, active sessions. |
| `GET` | `/api/corpus` | Corpus stats + indexed act metadata. |
| `GET` | `/api/samples` | Built-in sample documents. |
| `GET` | `/api/draft-types` | Supported draft template types. |
| `POST` | `/api/analyze` | Multipart upload (`file`, `language`) → analysis + sources + session. |
| `POST` | `/api/analyze/text` | JSON pasted text → analysis + sources + session. |
| `POST` | `/api/analyze/sample` | Analyze a built-in sample (`sampleId`, `language`). |
| `POST` | `/api/chat` | Grounded chat, optionally bound to a document `sessionId`. |
| `POST` | `/api/draft` | Generate an editable draft template. |
| `GET` | `/api/search?q=&k=&language=` | Search the law library directly. |
| `GET` | `/api/session/{id}` | Session status (no document text returned). |
| `DELETE` | `/api/session/{id}` | 1-click privacy wipe. |

Interactive API docs: `http://localhost:8000/docs`.

## Corpus & Retrieval Notes

- The corpus folder contains 40 statute PDFs plus `train.jsonl`.
- `train.jsonl` is a pretty-printed JSON array of `{"Instruction","Response"}` objects. It is deduplicated and filtered into roughly 13,000 Q&A pairs.
- Statute PDFs are split with section-aware chunking. Table-of-contents pages are skipped, and CPC Orders/Schedules and statute Schedules are not mislabeled as principal sections.
- Two Hindi PDFs are currently skipped during ingestion because their legacy font encoding makes the extracted text unreadable: `hma-1955-hi.pdf` and `ni-act-1881-hi.pdf`. Their English counterparts and the Q&A corpus are still indexed.
- Query expansion maps old criminal-law references (`IPC`, `CrPC`, `Evidence Act`) to current law (`BNS`, `BNSS`, `BSA`) and expands common legal topics and number words.
- The built-in Q&A dataset includes topics beyond the PDF set (tax, company law, etc.). Answers in mock mode are retrieval previews and may not directly answer every question; live Gemini mode produces a synthesized answer with citations.

## Tests

```powershell
cd A:\wakeelsaab\backend
.\.venv\Scripts\python.exe -m pytest -q

cd A:\wakeelsaab\client
npm run typecheck
npm run build
```

The backend suite covers chunking, query expansion/ranking, API routes, mock analysis/chat/draft flows, and privacy wipe. Tests force `LLM_PROVIDER=mock` so they do not call external services.

## Privacy & Security

- Uploads are handled in memory; there is no public uploads directory or database write for user documents.
- Sessions expire after 30 minutes and are purged in the background; shutdown wipes all sessions.
- The **Wipe** button calls `DELETE /api/session/{id}`, clears local state, and clears browser storage.
- API keys are read only from environment variables and are never committed. `.env` is git-ignored.
- Do not upload documents containing passwords, OTPs, or unnecessary personal identifiers.

## Known Limitations

- Mock mode is retrieval-based and heuristic; it is not a substitute for an LLM or an advocate.
- State-specific rules and amendments are not exhaustively modelled.
- Scanned documents need Gemini vision or locally installed Tesseract OCR.
- Live AI quality and availability depend on the configured Gemini API key and model.
- This project is for educational and informational use only.
