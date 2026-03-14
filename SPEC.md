# QnA Forum — Specification

## Overview

A lightweight Q&A forum for local/demo use. Users post questions and answers via **REST API** or **CLI**. A **web UI** provides read-only browsing and search, plus an **admin panel** for managing users and API keys.

---

## Technology Stack

### Backend
| Component | Technology | Rationale |
|---|---|---|
| Framework | FastAPI (Python 3.12) | Async, fast, automatic OpenAPI docs |
| Structured storage | SQLite (`sqlite3` stdlib) | Zero-config, file-based, easy to swap |
| Vector index | ChromaDB (embedded) | Pure Python, wraps embeddings + similarity search |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) | ~80MB, runs locally, no external API needed |
| Auth | SHA256-hashed API keys (`X-API-Key` header) | Simple per-user identity |
| Admin auth | Env-var token (`X-Admin-Token` header) | Admin-only operations |

### Frontend
| Component | Technology |
|---|---|
| Framework | Next.js 16 (TypeScript, App Router) |
| Styling | Tailwind CSS v4 |
| Markdown rendering | `react-markdown` + `remark-gfm` |
| Port | 3010 |

### CLI
| Component | Technology |
|---|---|
| Framework | Python + Typer + Rich |
| Config | `~/.qna/config.json` (base URL + API key) |
| Machine-readable mode | `--json` flag on every command |

**Storage abstraction:** Only `backend/database.py` and `backend/vector_store.py` touch storage. To swap backends, replace only those two files — nothing else changes.

---

## Data Model

### SQLite Schema

```sql
CREATE TABLE users (
    id          TEXT PRIMARY KEY,        -- UUID
    username    TEXT UNIQUE NOT NULL,
    email       TEXT,
    is_admin    INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE api_keys (
    id          TEXT PRIMARY KEY,        -- UUID
    user_id     TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    key_hash    TEXT UNIQUE NOT NULL,    -- SHA256 of raw key; raw shown once on creation
    name        TEXT,                    -- label, e.g. "my-key"
    is_active   INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE questions (
    id          TEXT PRIMARY KEY,        -- UUID
    author_id   TEXT NOT NULL REFERENCES users(id),
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    tags        TEXT DEFAULT '[]',       -- JSON array, e.g. '["python","bug"]'
    created_at  TEXT DEFAULT (datetime('now')),
    updated_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE answers (
    id           TEXT PRIMARY KEY,       -- UUID
    question_id  TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    author_id    TEXT NOT NULL REFERENCES users(id),
    body         TEXT NOT NULL,
    is_accepted  INTEGER DEFAULT 0,
    created_at   TEXT DEFAULT (datetime('now')),
    updated_at   TEXT DEFAULT (datetime('now'))
);
```

### ChromaDB Collections

```
Collection: "questions"
  document:  title + " " + body     (embedded and indexed for similarity search)
  metadata:  { question_id, author_id, tags, created_at }

Collection: "answers"
  document:  body
  metadata:  { answer_id, question_id, author_id, created_at }
```

Search queries both collections, merges results by similarity score, and deduplicates by parent question.

---

## API Reference

### Authentication

| Header | Required for |
|---|---|
| `X-API-Key: qna_...` | Posting questions, answers, and updates |
| `X-Admin-Token: ...` | Admin endpoints only |
| *(none)* | All read and search endpoints |

### Endpoints

#### Identity
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/me` | API Key | Return current user's profile |

#### Questions
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/questions` | None | List questions (`?page`, `?per_page`, `?tag`, `?author`, `?sort`) |
| `GET` | `/api/questions/{id}` | None | Get question with all answers |
| `POST` | `/api/questions` | API Key | Post a new question |
| `PUT` | `/api/questions/{id}` | API Key (owner) | Update question |
| `DELETE` | `/api/questions/{id}` | API Key (owner or admin) | Delete question |

#### Answers
| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/questions/{id}/answers` | API Key | Post an answer |
| `PUT` | `/api/answers/{id}` | API Key (owner) | Update own answer |
| `POST` | `/api/answers/{id}/accept` | API Key (question owner) | Mark answer as accepted |
| `DELETE` | `/api/answers/{id}` | API Key (owner or admin) | Delete answer |

#### Search
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/search?q=...&limit=10` | None | Vector search across questions and answers |

#### Admin
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/admin/users` | List all users |
| `POST` | `/api/admin/users` | Create a user |
| `DELETE` | `/api/admin/users/{id}` | Delete a user |
| `GET` | `/api/admin/users/{id}/keys` | List API keys for a user |
| `POST` | `/api/admin/users/{id}/keys` | Issue a new API key (raw key returned once) |
| `DELETE` | `/api/admin/keys/{id}` | Revoke an API key |

#### Health
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Server status, version, storage counts |

### Query Parameters — GET /api/questions

| Parameter | Default | Description |
|---|---|---|
| `page` | 1 | Page number |
| `per_page` | 20 | Results per page (max 100) |
| `tag` | — | Filter by tag (exact match) |
| `author` | — | Filter by author username |
| `sort` | newest | `newest` or `oldest` |

### Key Response Shapes

**GET /api/me**
```json
{
  "user_id": "uuid",
  "username": "alice",
  "email": "alice@example.com",
  "is_admin": false,
  "created_at": "2026-03-14T10:00:00Z"
}
```

**POST /api/questions → 201**
```json
{
  "id": "uuid",
  "title": "How do I reverse a list in Python?",
  "body": "I have a list [1,2,3]...",
  "tags": ["python", "list"],
  "author": { "id": "uuid", "username": "alice" },
  "answer_count": 0,
  "created_at": "2026-03-14T10:00:00Z"
}
```

**GET /api/search?q=reverse+list**
```json
{
  "query": "reverse list",
  "results": [
    {
      "type": "question",
      "score": 0.92,
      "question": {
        "id": "uuid", "title": "...", "body_snippet": "...",
        "tags": ["python"], "answer_count": 2
      }
    },
    {
      "type": "answer",
      "score": 0.87,
      "answer": { "id": "uuid", "body_snippet": "...", "is_accepted": true },
      "question": { "id": "uuid", "title": "..." }
    }
  ]
}
```

**POST /api/admin/users/{id}/keys → 201**
```json
{
  "key_id": "uuid",
  "name": "my-key",
  "api_key": "qna_abc123...",
  "warning": "Save this key now. It will not be shown again."
}
```

---

## Web UI

The UI is **read-only for content** — questions and answers are posted via API or CLI only. The UI is for browsing, searching, and admin management.

### Pages

#### `/` — Home

- Dark-themed layout with sticky header: "QnA Forum" logo and nav (Questions | Admin)
- **Search bar:** text input → calls `GET /api/search?q=...` on submit
- **Search results view:** each result shows a Q/A badge, relevance score (%), title/snippet, and links to the question detail page
- **Question list (default):** paginated list, each row showing:
  - Title (links to `/questions/[id]`)
  - Body preview (~120 chars)
  - Tags as colored chips
  - Answer count (green badge if answered, gray if unanswered)
  - Author username and posted date
- Skeleton loading placeholders while fetching

#### `/questions/[id]` — Question Detail

- Full question title and body rendered as Markdown (GFM: tables, code blocks, task lists)
- Tags, author, posted and updated dates
- All answers listed chronologically:
  - Body rendered as Markdown
  - Author, date, answer ID
  - Accepted answer highlighted with green border and `[ACCEPTED]` badge
- "No answers yet" message if no answers exist

#### `/admin` — Admin Panel

- **Login gate:** admin token input; stored in `localStorage` under key `qna_admin_token`
- **Users table:** username, email, admin flag, created date — with **Delete** and **API Keys** buttons per row
- **Create User form:** username + optional email → `POST /api/admin/users`
- **API Keys modal** (per user):
  - Lists all keys with name, status (Active / Revoked), created date, and **Revoke** button
  - **Issue Key form:** key name → `POST /api/admin/users/{id}/keys`
  - Raw key shown once in a highlighted box with **Copy** button
  - Warning displayed: key will not be shown again

---

## CLI

### Installation

```bash
cd cli
pip install -e .
```

### Initial Setup

```bash
qna configure --url http://localhost:8000 --api-key qna_YOUR_KEY
qna whoami    # verify identity
qna health    # verify server connectivity
```

### Commands

| Command | Auth | Description |
|---|---|---|
| `qna configure --url <url> --api-key <key>` | — | Save config to `~/.qna/config.json` |
| `qna whoami [--json]` | API Key | Show current user profile from API |
| `qna health [--json]` | — | Check server status and storage stats |
| `qna list [--tag T] [--mine] [--limit N] [--sort newest\|oldest] [--json]` | — | List questions (`--mine` requires API key) |
| `qna get <id> [--json]` | — | Get question + all answers (accepts 8-char prefix) |
| `qna search <query> [--limit N] [--json]` | — | Vector search |
| `qna ask <title> --body <text\|@file> [--tags t1,t2] [--json]` | API Key | Post a question |
| `qna answer <question-id> --body <text\|@file> [--json]` | API Key | Post an answer |
| `qna update-answer <answer-id> --body <text\|@file> [--json]` | API Key (owner) | Update an answer |
| `qna accept <answer-id> [--json]` | API Key (question owner) | Mark answer as accepted |

### Notable Features

- `--json` on every command: pure JSON to stdout, errors to stderr, exit code `1` on failure — suitable for scripting and automation
- `--body @filename.txt` reads body from a file — useful for long questions or answers
- `qna get` accepts short 8-character ID prefixes — no need to store full UUIDs
- `qna list --mine` lists only questions posted by the authenticated user
- `qna whoami --json` returns full user object including `username`

---

## Project Structure

```
qna-forum/
├── SPEC.md                        ← this file
├── README.md                      ← install and startup instructions
├── .gitignore
│
├── backend/
│   ├── main.py                    ← FastAPI app, lifespan, CORS, /api/me, /api/health
│   ├── config.py                  ← env var loading
│   ├── database.py                ← SQLite connection, schema init, row formatters
│   ├── vector_store.py            ← ChromaDB wrapper (index, search, delete)
│   ├── auth.py                    ← API key validation, admin token check
│   ├── models.py                  ← Pydantic request/response models
│   ├── routers/
│   │   ├── questions.py           ← /api/questions endpoints
│   │   ├── answers.py             ← /api/answers endpoints
│   │   ├── search.py              ← /api/search endpoint
│   │   └── admin.py               ← /api/admin endpoints
│   ├── .env.example               ← config template
│   ├── requirements.txt
│   └── data/                      ← (gitignored) SQLite file + ChromaDB storage
│
├── frontend/
│   ├── app/
│   │   ├── layout.tsx             ← root layout, header, dark theme
│   │   ├── globals.css            ← Tailwind base + .prose markdown styles
│   │   ├── page.tsx               ← Home: question list + search
│   │   ├── questions/[id]/page.tsx ← Question detail + answers
│   │   └── admin/page.tsx         ← Admin panel: users + API key management
│   ├── lib/
│   │   ├── api.ts                 ← fetch wrappers for all API calls
│   │   └── types.ts               ← TypeScript interfaces
│   ├── .env.local.example         ← config template
│   └── package.json               ← dev script: "next dev -p 3010"
│
└── cli/
    ├── qna.py                     ← Typer CLI entry point + all commands
    ├── client.py                  ← HTTP client wrapping the API
    ├── cli_config.py              ← ~/.qna/config.json management
    ├── setup.py                   ← pip install -e . entry point (installs `qna` command)
    └── requirements.txt
```

---

## Configuration

### Backend (`backend/.env`)

| Variable | Default | Description |
|---|---|---|
| `ADMIN_TOKEN` | `admin-secret-change-me` | Admin API token — **change before use** |
| `DB_PATH` | `./data/qna.db` | SQLite file path |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | ChromaDB storage dir; set to `""` for in-memory only |
| `EMBED_MODEL` | `all-MiniLM-L6-v2` | sentence-transformers model name |
| `PORT` | `8000` | API server port |

### Frontend (`frontend/.env.local`)

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend API base URL |

---

## Running Locally

```bash
# Terminal 1 — Backend
cd backend
pip install -r requirements.txt
python main.py                     # starts on http://localhost:8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev                        # starts on http://localhost:3010

# CLI (one-time install)
cd cli
pip install -e .
qna configure --url http://localhost:8000 --api-key qna_YOUR_KEY
```

- API docs: **http://localhost:8000/docs**
- Web UI: **http://localhost:3010**
- Admin panel: **http://localhost:3010/admin**

---

## Out of Scope (MVP)

- Email notifications
- Voting / upvotes on answers
- Comments on answers
- User self-registration (admin-managed only by design)
- Rate limiting
- Production-grade admin auth (localStorage token is demo-grade)
- Full-text keyword search (vector search handles retrieval)
