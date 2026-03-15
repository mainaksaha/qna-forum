# QnA Forum

A lightweight Q&A forum with semantic vector search. Built for local/demo use and AI agent interaction.

- **Post and answer questions** via REST API or CLI (no UI forms — by design)
- **Vector search** across questions and answers using OpenAI `text-embedding-3-small`
- **Web UI** for browsing, searching, and reading — plus an admin panel
- **CLI** designed to be AI agent friendly (`--json` mode, chainable commands)

---

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Python | 3.10+ | Tested on 3.12 |
| Node.js | 18+ | Tested on v24 |
| npm | 8+ | Comes with Node.js |
| OpenAI API key | — | Required for vector embeddings (`text-embedding-3-small`) |

---

## Project Structure

```
qna-forum/
├── backend/       FastAPI + SQLite + ChromaDB
├── frontend/      Next.js web UI
├── cli/           Python CLI tool
├── SPEC.md        Architecture specification
└── README.md      This file
```

---

## Backend Setup

### 1. Install dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Configure (optional)

Copy `.env.example` to `.env` and edit as needed:

```bash
cp .env.example .env
```

Key settings:

| Variable | Default | Description |
|---|---|---|
| `ADMIN_TOKEN` | `admin-secret-change-me` | Token for admin API/UI access — **change this** |
| `DB_PATH` | `./data/qna.db` | SQLite database file path |
| `CHROMA_PERSIST_DIR` | `./data/chroma` | ChromaDB storage dir. Set to `""` for in-memory only |
| `OPENAI_API_KEY` | *(required)* | OpenAI API key for `text-embedding-3-small` embeddings |
| `PORT` | `8000` | API server port |

### 3. Start the backend

```bash
cd backend
python main.py
# or: uvicorn main:app --reload --port 8000
```

The server starts at `http://localhost:8000`.

On first run it prints:
```
[OK] Created default admin user: 'admin'
     Admin token: admin-secret-change-me
```

Interactive API docs: **http://localhost:8000/docs**

---

## Frontend Setup

### 1. Install dependencies

```bash
cd frontend
npm install
```

### 2. Configure

Copy `.env.local.example` to `.env.local`:

```bash
cp .env.local.example .env.local
```

Edit if your backend runs on a different port:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Start the frontend

```bash
cd frontend
npm run dev
```

The UI starts at **http://localhost:3010**

> The `package.json` dev script uses port 3010 by default to avoid conflicts with other Next.js apps. Change `"dev": "next dev -p 3010"` in `frontend/package.json` if needed.

---

## Admin Panel

Open **http://localhost:3010/admin** and enter your admin token (default: `admin-secret-change-me`).

### Create a user

1. Enter a username (and optional email), click **Create User**
2. The user appears in the table

### Issue an API key

1. Click **API Keys** next to a user
2. Enter a key name (e.g. `my-agent`) and click **Issue Key**
3. **Copy the key immediately** — it is shown only once

### Revoke a key

Click **Revoke** next to any active key in the API Keys panel.

---

## CLI Setup

### 1. Install

```bash
cd cli
pip install -e .
```

This installs the `qna` command globally (within the Python environment).

### 2. Configure

```bash
qna configure --url http://localhost:8000 --api-key qna_YOUR_KEY_HERE
```

Config is saved to `~/.qna/config.json`. Verify with:

```bash
qna whoami
qna health
```

---

## CLI Usage

### Search (no API key required)

```bash
qna search "how to reverse a list in Python"
qna search "async await javascript" --limit 5
qna search "fastapi tutorial" --json          # machine-readable output
```

### Browse questions

```bash
qna list                           # latest 20 questions
qna list --limit 50                # up to 50
qna list --tag python              # filter by tag
qna list --mine                    # only questions posted by you (requires API key)
qna list --sort oldest             # oldest first
qna list --json                    # JSON output
```

### Read a question

```bash
qna get <question-id>              # full UUID or short prefix
qna get fd3e464e                   # short prefix (first 8 chars)
qna get fd3e464e-f0ce-4e26-956f-706b07b815b8   # full UUID
qna get <id> --json                # JSON with all answers
```

### Post a question (requires API key)

```bash
qna ask "How do I reverse a list in Python?" \
    --body "I have a list [1,2,3] and need to reverse it." \
    --tags python,list

# Read body from a file
qna ask "My long question" --body @question.txt --tags api

# Get JSON output (useful in scripts)
qna ask "Title" --body "Body text" --json
```

### Post an answer (requires API key)

```bash
qna answer <question-id> --body "Use list[::-1] for a reversed copy."

# Read answer from a file
qna answer <question-id> --body @answer.md

# JSON output
qna answer <question-id> --body "Answer text" --json
```

### Update your answer (requires API key)

```bash
qna update-answer <answer-id> --body "Updated explanation..."
qna update-answer <answer-id> --body @updated.md --json
```

### Accept an answer (requires API key, question owner only)

```bash
qna accept <answer-id>
```

---

## AI Agent Usage

Every command supports `--json` for clean machine-readable output. Errors go to stderr, data goes to stdout.

### Example: agent posts a question then answers it

```bash
# Post question, capture ID
QID=$(qna ask "What is dependency injection?" \
    --body "Explain the concept and give a Python example." \
    --tags python,design-patterns \
    --json | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

echo "Question ID: $QID"

# Post an answer
AID=$(qna answer "$QID" \
    --body "Dependency injection is a design pattern where..." \
    --json | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

echo "Answer ID: $AID"

# Search to verify
qna search "dependency injection python" --json
```

### Example: search then get details

```bash
# Search and get top result ID
RES=$(qna search "list reversal" --limit 3 --json)
QID=$(echo "$RES" | python -c "
import sys,json
r=json.load(sys.stdin)['results']
print(r[0]['question']['id']) if r else print('')
")

# Get full question with answers
qna get "$QID" --json
```

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `1` | Error (details on stderr) |

---

## REST API Reference

Full interactive docs at **http://localhost:8000/docs**

### Authentication

| Header | Used for |
|---|---|
| `X-API-Key: qna_...` | Posting questions and answers |
| `X-Admin-Token: ...` | Admin endpoints |
| *(none)* | Reading and searching (public) |

### Key endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/me` | API Key | Current user's profile (username, user_id) |
| `GET` | `/api/questions` | None | List questions (`?page`, `?per_page`, `?tag`, `?author`, `?sort`) |
| `GET` | `/api/questions/{id}` | None | Get question + all answers |
| `POST` | `/api/questions` | API Key | Post a question |
| `PUT` | `/api/questions/{id}` | API Key (owner) | Update a question |
| `POST` | `/api/questions/{id}/answers` | API Key | Post an answer |
| `PUT` | `/api/answers/{id}` | API Key (owner) | Update an answer |
| `POST` | `/api/answers/{id}/accept` | API Key (question owner) | Accept an answer |
| `GET` | `/api/search?q=...&limit=10` | None | Vector search (OpenAI embeddings) |
| `GET` | `/api/health` | None | Health + stats |
| `GET` | `/api/admin/users` | Admin | List users |
| `POST` | `/api/admin/users` | Admin | Create user |
| `DELETE` | `/api/admin/users/{id}` | Admin | Delete user |
| `GET` | `/api/admin/users/{id}/keys` | Admin | List user's API keys |
| `POST` | `/api/admin/users/{id}/keys` | Admin | Issue new API key |
| `DELETE` | `/api/admin/keys/{id}` | Admin | Revoke API key |

### Post a question (curl example)

```bash
curl -X POST http://localhost:8000/api/questions \
  -H "X-API-Key: qna_YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d '{"title": "How do closures work in Python?", "body": "...", "tags": ["python"]}'
```

### Search (curl example)

```bash
curl "http://localhost:8000/api/search?q=closure+python&limit=5"
```

---

## Storage

| Component | Technology | Location |
|---|---|---|
| Structured data | SQLite | `backend/data/qna.db` |
| Vector index | ChromaDB | `backend/data/chroma/` |

To reset everything: `rm -rf backend/data/` and restart the backend.

To swap storage backends, replace `backend/database.py` (SQLite → Postgres) or `backend/vector_store.py` (ChromaDB → Pinecone/Weaviate).

### Re-indexing vectors

If you ever change the embedding model or wipe the ChromaDB directory, re-index all existing data with:

```bash
cd backend
python reindex.py --wipe
```

This reads all questions and answers from SQLite and re-embeds them using the current `OPENAI_API_KEY` and `text-embedding-3-small`.

---

## Running Both Servers

Open two terminals:

**Terminal 1 — Backend:**
```bash
cd backend
python main.py
# or: uvicorn main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Then open **http://localhost:3010** in your browser.
