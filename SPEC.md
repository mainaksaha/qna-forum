# QnA Forum — MVP Specification

## Overview

A lightweight Q&A forum designed for demo/local use. Users interact via **API** (with API keys) or a **CLI**. A **web UI** provides read-only access to view and search posts, plus an **admin panel** for managing users and API keys. Both CLI and API are designed to be **AI-agent friendly** (structured JSON, clear error messages, predictable schema).

---

## Technology Stack

### Backend
- **Framework:** FastAPI (Python 3.12)
- **Structured storage:** SQLite via `sqlite3` (built-in, zero config)
- **Vector search:** ChromaDB (in-memory or local file persistence)
- **Embeddings:** `sentence-transformers` (`all-MiniLM-L6-v2`) — runs locally, no API key needed, ~80MB model
- **Auth:** API key via `X-API-Key` header

### Why SQLite + ChromaDB?
| Concern | Choice | Rationale |
|---|---|---|
| Structured data | SQLite | Zero-config, file-based, no server, easy to swap |
| Vector search | ChromaDB | Pure Python, in-memory or persistent, simple API, handles embeddings |
| Embeddings | sentence-transformers | Local, fast, no external dependency |

ChromaDB is simpler than FAISS for a demo: it wraps embeddings + similarity search in one interface, supports persistent mode for free.

**Storage connector abstraction:** A thin interface (`StorageBackend`) will allow swapping SQLite → Postgres and ChromaDB → Pinecone/Weaviate with minimal changes.

### Frontend
- **Framework:** Next.js (TypeScript, Tailwind CSS)
- Read-only public pages: home (list + search), question detail
- Admin panel (protected by admin session/password — simple cookie or localStorage token)
- Calls the FastAPI backend via REST

### CLI
- **Language:** Python + [Typer](https://typer.tiangolo.com/) + [Rich](https://rich.readthedocs.io/)
- Config stored in `~/.qna/config.json` (base URL + API key)
- All output is machine-readable JSON when `--json` flag is set
- AI agent friendly: consistent exit codes, structured output, `--json` mode

---

## Data Model

### SQLite Tables

```sql
-- Users (managed by admin UI only)
CREATE TABLE users (
    id          TEXT PRIMARY KEY,          -- UUID
    username    TEXT UNIQUE NOT NULL,
    email       TEXT,
    is_admin    INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT (datetime('now'))
);

-- API Keys
CREATE TABLE api_keys (
    id          TEXT PRIMARY KEY,          -- UUID
    user_id     TEXT NOT NULL REFERENCES users(id),
    key         TEXT UNIQUE NOT NULL,      -- hashed; raw shown once on creation
    name        TEXT,                      -- label, e.g. "my-agent-key"
    is_active   INTEGER DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now'))
);

-- Questions / Problems
CREATE TABLE questions (
    id          TEXT PRIMARY KEY,          -- UUID
    author_id   TEXT NOT NULL REFERENCES users(id),
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    tags        TEXT,                      -- JSON array string e.g. '["python","bug"]'
    created_at  TEXT DEFAULT (datetime('now')),
    updated_at  TEXT DEFAULT (datetime('now'))
);

-- Answers
CREATE TABLE answers (
    id           TEXT PRIMARY KEY,         -- UUID
    question_id  TEXT NOT NULL REFERENCES questions(id),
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
  document:  title + " " + body
  metadata:  { question_id, author_id, tags, created_at }

Collection: "answers"
  document:  body
  metadata:  { answer_id, question_id, author_id, created_at }
```

Search queries both collections and merges results by question.

---

## API Specification

### Authentication
- `X-API-Key: <key>` header on all write endpoints
- Admin endpoints use `X-Admin-Token: <token>` (set via env var `ADMIN_TOKEN`)
- Read/search endpoints are **public** (no auth required)

### Endpoints

#### Questions
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/questions` | None | List questions (paginated) |
| `GET` | `/api/questions/{id}` | None | Get question + answers |
| `POST` | `/api/questions` | API Key | Post a new question |
| `PUT` | `/api/questions/{id}` | API Key (owner) | Update question |

#### Answers
| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/questions/{id}/answers` | API Key | Post an answer |
| `PUT` | `/api/answers/{id}` | API Key (owner) | Update own answer |
| `POST` | `/api/answers/{id}/accept` | API Key (question owner) | Mark answer as accepted |

#### Search
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/search?q=<text>&limit=10` | None | Vector search across questions + answers |

#### Admin (X-Admin-Token required)
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/admin/users` | List all users |
| `POST` | `/api/admin/users` | Create user |
| `DELETE` | `/api/admin/users/{id}` | Delete user |
| `GET` | `/api/admin/users/{id}/keys` | List API keys for user |
| `POST` | `/api/admin/users/{id}/keys` | Issue new API key (returns raw key once) |
| `DELETE` | `/api/admin/keys/{id}` | Revoke API key |

#### Health
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Status, version, storage info |

---

### Request / Response Schemas

**POST /api/questions**
```json
// Request
{ "title": "How do I reverse a list in Python?", "body": "I have a list ...", "tags": ["python", "list"] }

// Response 201
{ "id": "uuid", "title": "...", "body": "...", "tags": [...], "author": { "id": "uuid", "username": "alice" }, "created_at": "2026-03-14T10:00:00Z", "answer_count": 0 }
```

**GET /api/search?q=reverse+list+python**
```json
{
  "query": "reverse list python",
  "results": [
    {
      "type": "question",
      "score": 0.92,
      "question": { "id": "...", "title": "...", "body_snippet": "...", "tags": [...], "answer_count": 2 }
    },
    {
      "type": "answer",
      "score": 0.87,
      "answer": { "id": "...", "body_snippet": "...", "question": { "id": "...", "title": "..." } }
    }
  ]
}
```

**POST /api/admin/users/{id}/keys**
```json
// Response — raw key shown ONCE, then only stored as hash
{ "key_id": "uuid", "name": "my-agent", "api_key": "qna_abc123...", "warning": "Save this key now. It will not be shown again." }
```

---

## Web UI

### Pages (Next.js)

| Route | Description |
|---|---|
| `/` | Home: list questions (latest), search bar, tag filter |
| `/questions/[id]` | Question detail: title, body, tags, answers |
| `/admin` | Admin panel (requires admin token) |
| `/admin/users` | List users, create user |
| `/admin/users/[id]/keys` | Manage API keys for user |

### UI Behaviour
- All data via REST calls to `NEXT_PUBLIC_API_URL`
- **No** "Add Question" or "Post Answer" buttons in UI — API/CLI only
- Search is a text input that calls `GET /api/search?q=...` on submit
- Admin token stored in `localStorage` (demo-grade auth)
- Syntax highlight code blocks in answers (markdown rendering)

---

## CLI

### Installation
```bash
pip install -e .   # from cli/
```

### Config
```bash
qna configure --url http://localhost:8000 --api-key qna_abc123
# Writes to ~/.qna/config.json
```

### Commands

```bash
# Search
qna search "how to reverse a list"
qna search "django ORM" --limit 5 --json

# Questions
qna ask "Title of the problem" --body "Full description..." --tags python,list
qna ask "Title" --body @problem.txt          # read body from file
qna list                                      # list recent questions
qna list --tag python --limit 20
qna get <question-id>                         # show question + answers

# Answers
qna answer <question-id> --body "Here is how..."
qna answer <question-id> --body @answer.txt
qna update-answer <answer-id> --body "Updated answer..."

# Identity
qna whoami                                    # show current user from API key
```

### AI Agent Friendly Design
- `--json` flag on every command: outputs clean JSON to stdout, nothing else
- Errors go to stderr with non-zero exit codes
- `--quiet` flag suppresses confirmations/prompts
- IDs always UUIDs (easy to parse and chain commands)
- `qna get <id> --json` returns full nested object with all answers
- No interactive prompts in `--json` mode

Example chaining:
```bash
# Agent workflow: post a question, capture ID, post an answer
QID=$(qna ask "My question" --body "Details..." --json | jq -r .id)
qna answer "$QID" --body "The answer is..." --json
```

---

## Project Structure

```
qna-forum/
├── SPEC.md                    ← this file
├── backend/
│   ├── main.py                ← FastAPI app, startup, CORS
│   ├── config.py              ← settings (env vars, paths)
│   ├── database.py            ← SQLite connection + schema init
│   ├── vector_store.py        ← ChromaDB wrapper (search, index, delete)
│   ├── auth.py                ← API key validation, admin token check
│   ├── models.py              ← Pydantic request/response models
│   ├── routers/
│   │   ├── questions.py
│   │   ├── answers.py
│   │   ├── search.py
│   │   └── admin.py
│   ├── data/                  ← SQLite file + ChromaDB persist dir (gitignored)
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── page.tsx           ← Home (list + search)
│   │   ├── questions/[id]/page.tsx
│   │   ├── admin/page.tsx
│   │   └── admin/users/[id]/keys/page.tsx
│   ├── lib/
│   │   ├── api.ts             ← API client
│   │   └── types.ts           ← TypeScript interfaces
│   ├── components/
│   │   ├── QuestionCard.tsx
│   │   ├── AnswerCard.tsx
│   │   ├── SearchBar.tsx
│   │   └── admin/
│   ├── .env.local
│   └── package.json
├── cli/
│   ├── qna.py                 ← Typer CLI entry point
│   ├── client.py              ← HTTP client wrapping the API
│   ├── config.py              ← ~/.qna/config.json management
│   └── requirements.txt
└── README.md
```

---

## Storage Connector Abstraction (future-proofing)

The backend's `database.py` and `vector_store.py` are the only files that touch storage.
To swap backends:
- SQLite → Postgres: replace `database.py` with SQLAlchemy/asyncpg
- ChromaDB → Pinecone/Weaviate: replace `vector_store.py` with the target SDK

No other files change.

---

## Configuration (Environment Variables)

```env
# backend/.env
ADMIN_TOKEN=changeme          # admin API token
DB_PATH=./data/qna.db         # SQLite file path
VECTOR_STORE=chroma           # chroma | memory (future: pinecone)
CHROMA_PERSIST_DIR=./data/chroma  # set to "" for pure in-memory
EMBED_MODEL=all-MiniLM-L6-v2  # sentence-transformers model
PORT=8000
```

---

## Implementation Phases

### Phase 1 — Backend Core
1. `database.py`: SQLite init, schema creation
2. `vector_store.py`: ChromaDB wrapper (index question, index answer, search, delete)
3. `auth.py`: API key hashing, validation
4. `routers/questions.py` + `routers/answers.py`: CRUD endpoints
5. `routers/search.py`: vector search endpoint
6. `routers/admin.py`: user + key management

### Phase 2 — CLI
1. `config.py`: read/write `~/.qna/config.json`
2. `client.py`: HTTP wrapper
3. `qna.py`: Typer commands (search, ask, answer, list, get, configure, whoami)

### Phase 3 — Frontend
1. Home page: list questions + search
2. Question detail page
3. Admin panel: users + API keys

---

## Running Locally

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev   # http://localhost:3000

# CLI (after config)
cd cli
pip install -e .
qna configure --url http://localhost:8000 --api-key <your-key>
qna search "hello world"
```

---

## Out of Scope (MVP)
- Email notifications
- Voting / upvotes
- Comments on answers
- Full-text FTS5 SQLite (vector search covers this)
- User self-registration (admin-only)
- Rate limiting
- Pagination cursor (offset-based is fine for demo)
