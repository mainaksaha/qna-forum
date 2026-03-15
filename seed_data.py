"""
Seed the QnA Forum with real environment knowledge from CLAUDE.md.
Covers: Windows + Anaconda Python, FastAPI/uvicorn, Next.js, Playwright,
        Git, Vercel, Supabase, ChromaDB, and general dev workflow issues.

Usage:
    python seed_data.py [--url http://localhost:8001] [--admin-token admin-secret-change-me]
"""

import argparse
import json
import sys
import requests

# ── Config ────────────────────────────────────────────────────────────────────

DEFAULT_URL = "http://localhost:8001"
DEFAULT_ADMIN_TOKEN = "admin-secret-change-me"

SEED_USER = "saha_"
SEED_USER_EMAIL = "saha@local"
KEY_NAME = "seed-key"

# ── Q&A Content ───────────────────────────────────────────────────────────────

QA = [
    # ── Python / Conda / Windows ────────────────────────────────────────────

    {
        "title": "Python command not found on Windows with Anaconda installed",
        "body": (
            "Running `python script.py` in a terminal on Windows 10 gives "
            "'Python was not found; run without arguments to install from the Microsoft Store'. "
            "Anaconda is installed but the conda environments are not on the system PATH. "
            "How do I run Python reliably without modifying PATH?"
        ),
        "tags": ["python", "windows", "conda", "path"],
        "answer": (
            "Use the **absolute path** to the Python executable instead of relying on PATH.\n\n"
            "**Base environment:**\n"
            "```\n"
            "\"C:\\Users\\saha_\\anaconda3\\python.exe\" script.py\n"
            "```\n\n"
            "**Specific conda environment (pattern):**\n"
            "```\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\<ENV_NAME>\\python.exe\" script.py\n"
            "```\n\n"
            "**Examples:**\n"
            "```\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" script.py\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py310\\python.exe\" script.py\n"
            "```\n\n"
            "This works regardless of which shell you are in and does not require activating "
            "the environment first. Always quote paths that might contain spaces."
        ),
        "accept": True,
    },

    {
        "title": "conda command not found in terminal — how to run conda on Windows",
        "body": (
            "Typing `conda env list` or `conda install` in a terminal returns "
            "'conda is not recognized as an internal or external command'. "
            "Anaconda is installed at C:\\Users\\saha_\\anaconda3. "
            "How do I run conda commands without initializing the shell?"
        ),
        "tags": ["conda", "windows", "anaconda", "path"],
        "answer": (
            "Use the **full path to the conda executable**:\n\n"
            "```\n"
            "\"C:\\Users\\saha_\\anaconda3\\Scripts\\conda.exe\" env list\n"
            "```\n\n"
            "**Common conda operations with full path:**\n"
            "```bash\n"
            "# List environments\n"
            "\"C:\\Users\\saha_\\anaconda3\\Scripts\\conda.exe\" env list\n\n"
            "# Create new environment\n"
            "\"C:\\Users\\saha_\\anaconda3\\Scripts\\conda.exe\" create -n myenv python=3.12 -y\n\n"
            "# Install package into environment\n"
            "\"C:\\Users\\saha_\\anaconda3\\Scripts\\conda.exe\" install -n py312 requests -y\n\n"
            "# Remove environment\n"
            "\"C:\\Users\\saha_\\anaconda3\\Scripts\\conda.exe\" env remove -n myenv\n"
            "```\n\n"
            "**Tip:** Add `timeout: 300000` (5 minutes) when running conda install — "
            "package downloads can take a long time on slow connections."
        ),
        "accept": True,
    },

    {
        "title": "How to check which Python version is in a conda environment without activating it",
        "body": (
            "I have multiple conda environments (py37, py310, py311, py312). "
            "How do I check the Python version in each one without running `conda activate`?"
        ),
        "tags": ["python", "conda", "windows"],
        "answer": (
            "Call Python with `--version` using the absolute path to the environment's executable:\n\n"
            "```bash\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" --version\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py311\\python.exe\" --version\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py310\\python.exe\" --version\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py37\\python.exe\"  --version\n"
            "```\n\n"
            "**Available environments on this machine:**\n"
            "| Environment | Python | Location |\n"
            "|---|---|---|\n"
            "| base | 3.9.13 | `C:\\Users\\saha_\\anaconda3\\python.exe` |\n"
            "| py37 | 3.7.15 | `C:\\Users\\saha_\\anaconda3\\envs\\py37` |\n"
            "| py310 | 3.10.15 | `C:\\Users\\saha_\\anaconda3\\envs\\py310` |\n"
            "| py311 | 3.11.7 | `C:\\Users\\saha_\\anaconda3\\envs\\py311` |\n"
            "| py312 | 3.12.12 | `C:\\Users\\saha_\\anaconda3\\envs\\py312` |\n\n"
            "For most new projects use **py312** — it is the newest stable environment."
        ),
        "accept": True,
    },

    {
        "title": "UnicodeEncodeError: charmap codec can't encode character on Windows Python print",
        "body": (
            "Python script crashes with:\n"
            "```\n"
            "UnicodeEncodeError: 'charmap' codec can't encode character '\\u2713' in position 0\n"
            "```\n"
            "This happens when printing characters like ✓ ✗ → — in the terminal or in Rich output. "
            "The machine is Windows 10 and the default encoding is cp1252."
        ),
        "tags": ["python", "windows", "unicode", "encoding", "rich"],
        "answer": (
            "Windows terminals default to **cp1252** which cannot encode most Unicode symbols. "
            "There are several fixes:\n\n"
            "**1. Replace Unicode symbols with ASCII equivalents (most portable):**\n"
            "```python\n"
            "# Instead of:  print('✓ Done')  or  print('→ Next')\n"
            "print('[OK] Done')\n"
            "print('-> Next')\n"
            "print('(none)')   # instead of —\n"
            "```\n\n"
            "**2. For Rich console output, use `legacy_windows=False`:**\n"
            "```python\n"
            "from rich.console import Console\n"
            "console = Console(legacy_windows=False)\n"
            "```\n\n"
            "**3. Set the environment variable before running:**\n"
            "```bash\n"
            "set PYTHONIOENCODING=utf-8\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" script.py\n"
            "```\n\n"
            "**4. Force UTF-8 at script start:**\n"
            "```python\n"
            "import sys, io\n"
            "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')\n"
            "```\n\n"
            "The most reliable solution for CLI tools is option 1 (ASCII only) — "
            "it works everywhere without configuration."
        ),
        "accept": True,
    },

    # ── FastAPI / Uvicorn ────────────────────────────────────────────────────

    {
        "title": "Run FastAPI with 'python main.py' instead of the uvicorn CLI command",
        "body": (
            "The standard way to run FastAPI is `uvicorn main:app --reload`. "
            "Is there a way to just run `python main.py` so it is easier to start?"
        ),
        "tags": ["fastapi", "uvicorn", "python"],
        "answer": (
            "Add a `__main__` block to `main.py` that calls uvicorn programmatically:\n\n"
            "```python\n"
            "# At the bottom of main.py\n"
            "if __name__ == '__main__':\n"
            "    import uvicorn\n"
            "    uvicorn.run('main:app', host='0.0.0.0', port=8000, reload=True)\n"
            "```\n\n"
            "Then start the server with:\n"
            "```bash\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" main.py\n"
            "```\n\n"
            "This is equivalent to the uvicorn CLI command. Uvicorn is still required as a "
            "dependency (`pip install uvicorn[standard]`) — it just runs via Python rather than "
            "being called directly from the shell.\n\n"
            "Use the `PORT` env var to make the port configurable:\n"
            "```python\n"
            "import os\n"
            "PORT = int(os.getenv('PORT', 8000))\n\n"
            "if __name__ == '__main__':\n"
            "    import uvicorn\n"
            "    uvicorn.run('main:app', host='0.0.0.0', port=PORT, reload=True)\n"
            "```"
        ),
        "accept": True,
    },

    {
        "title": "CORS errors between FastAPI backend and Next.js frontend on localhost",
        "body": (
            "Next.js frontend at `http://localhost:3000` calls FastAPI backend at `http://localhost:8000`. "
            "Browser shows: `Access to fetch at 'http://localhost:8000/api/...' from origin "
            "'http://localhost:3000' has been blocked by CORS policy`. "
            "How do I fix CORS in FastAPI?"
        ),
        "tags": ["fastapi", "nextjs", "cors", "python"],
        "answer": (
            "Add `CORSMiddleware` to the FastAPI app in `main.py`:\n\n"
            "```python\n"
            "from fastapi import FastAPI\n"
            "from fastapi.middleware.cors import CORSMiddleware\n\n"
            "app = FastAPI()\n\n"
            "app.add_middleware(\n"
            "    CORSMiddleware,\n"
            "    allow_origins=['*'],          # or specify ['http://localhost:3000']\n"
            "    allow_credentials=True,\n"
            "    allow_methods=['*'],\n"
            "    allow_headers=['*'],\n"
            ")\n"
            "```\n\n"
            "**For production**, replace `allow_origins=['*']` with the actual frontend URL:\n"
            "```python\n"
            "allow_origins=[\n"
            "    'http://localhost:3000',\n"
            "    'https://your-app.vercel.app',\n"
            "]\n"
            "```\n\n"
            "**Important:** The middleware must be added *before* including routers."
        ),
        "accept": True,
    },

    {
        "title": "FastAPI startup code — how to run initialization logic when the server starts",
        "body": (
            "I need to initialize a database connection and create tables when my FastAPI "
            "app starts. What is the correct modern way to run startup code in FastAPI?"
        ),
        "tags": ["fastapi", "python", "startup", "lifespan"],
        "answer": (
            "Use the **lifespan context manager** (the modern approach since FastAPI 0.93+). "
            "The old `@app.on_event('startup')` decorator is deprecated.\n\n"
            "```python\n"
            "from contextlib import asynccontextmanager\n"
            "from fastapi import FastAPI\n\n"
            "@asynccontextmanager\n"
            "async def lifespan(app: FastAPI):\n"
            "    # --- Startup ---\n"
            "    init_db()           # create tables if not exist\n"
            "    load_models()       # load ML models, etc.\n"
            "    print('[OK] Server started')\n"
            "    yield\n"
            "    # --- Shutdown (runs when server stops) ---\n"
            "    cleanup()\n\n"
            "app = FastAPI(lifespan=lifespan)\n"
            "```\n\n"
            "Everything before `yield` runs at startup; everything after runs at shutdown. "
            "If you only need startup code, just omit anything after `yield`."
        ),
        "accept": True,
    },

    {
        "title": "Port already in use when starting uvicorn or Next.js dev server on Windows",
        "body": (
            "Starting uvicorn or Next.js dev server fails with 'address already in use' on port 8000 or 3000. "
            "How do I find what is using the port and either kill it or use a different port?"
        ),
        "tags": ["windows", "port", "uvicorn", "nextjs", "networking"],
        "answer": (
            "**Find what process is using a port:**\n"
            "```bash\n"
            "netstat -ano | findstr \":8000\"\n"
            "# Shows: TCP  127.0.0.1:8000  ...  LISTENING  <PID>\n\n"
            "# Get the process name from the PID:\n"
            "wmic process where \"ProcessId=<PID>\" get CommandLine\n"
            "```\n\n"
            "**Option A — Kill the process:**\n"
            "```bash\n"
            "taskkill /PID <PID> /F\n"
            "```\n\n"
            "**Option B — Use a different port:**\n"
            "```bash\n"
            "# FastAPI / uvicorn\n"
            "python main.py   # change PORT in .env\n"
            "# or: uvicorn main:app --port 8001\n\n"
            "# Next.js\n"
            "npm run dev -- -p 3010\n"
            "# or bake the port into package.json: \"dev\": \"next dev -p 3010\"\n"
            "```\n\n"
            "**This machine's typical port usage:**\n"
            "- 8000 → rebalancerai backend\n"
            "- 8001 → qna-forum backend\n"
            "- 3000 → default Next.js\n"
            "- 3010 → qna-forum frontend\n"
            "- 3001+ → other Next.js apps"
        ),
        "accept": True,
    },

    # ── Next.js ─────────────────────────────────────────────────────────────

    {
        "title": "Catch TypeScript and build errors in Next.js before committing to git",
        "body": (
            "How do I make sure my Next.js app has no TypeScript errors before I commit? "
            "The dev server sometimes allows type errors that cause the Vercel deploy to fail."
        ),
        "tags": ["nextjs", "typescript", "build", "vercel", "git"],
        "answer": (
            "Run `npm run build` before every commit — it performs a full TypeScript check "
            "and static export, the same way Vercel builds it.\n\n"
            "```bash\n"
            "cd frontend\n"
            "npm run build\n"
            "```\n\n"
            "If the build succeeds with no errors, it is safe to commit and push.\n\n"
            "**Common TypeScript errors and fixes:**\n\n"
            "| Error | Fix |\n"
            "|---|---|\n"
            "| `Type 'X' is not assignable to type 'Y'` | Check your type definitions in `lib/types.ts` |\n"
            "| `Cannot find module` | Run `npm install` to restore missing packages |\n"
            "| `Property does not exist` | Add the missing property to the TypeScript interface |\n"
            "| `'X' is possibly undefined` | Add null check: `if (!x) return` or use `x?.property` |\n\n"
            "**Recommended workflow:**\n"
            "```bash\n"
            "npm run build          # catch errors\n"
            "git add -p             # stage specific changes\n"
            "git commit -m \"...\"    # commit only after clean build\n"
            "git push               # triggers Vercel auto-deploy\n"
            "```"
        ),
        "accept": True,
    },

    {
        "title": "Next.js create-next-app creates a nested .git repo inside an existing git project",
        "body": (
            "I ran `npx create-next-app@latest frontend` inside my project root which already "
            "has a git repo. Now `frontend/` has its own `.git` directory, which means git "
            "treats it as a submodule and won't track the frontend files. How do I fix this?"
        ),
        "tags": ["git", "nextjs", "submodule", "windows"],
        "answer": (
            "Remove the nested `.git` directory and re-add the frontend files to the parent repo:\n\n"
            "```bash\n"
            "# From the project root (parent git repo)\n\n"
            "# 1. Remove frontend from git's index (if already staged as submodule)\n"
            "git rm --cached -f frontend\n\n"
            "# 2. Delete the nested .git directory\n"
            "rm -rf frontend/.git\n\n"
            "# 3. Add all frontend files to the parent repo\n"
            "git add frontend/\n\n"
            "# 4. Commit\n"
            "git commit -m \"Add frontend as part of monorepo\"\n"
            "```\n\n"
            "**Prevent this in future:** Pass `--skip-git` when creating the Next.js app:\n"
            "```bash\n"
            "npx create-next-app@latest frontend --skip-git\n"
            "```"
        ),
        "accept": True,
    },

    # ── Playwright / Testing ─────────────────────────────────────────────────

    {
        "title": "Playwright click on anchor link does not navigate in Next.js app",
        "body": (
            "In a Playwright test, I click a link with `page.click(\"a[href*='/questions/']\")` "
            "but the page URL does not change — it stays on the original page. "
            "This happens with Next.js client-side routing."
        ),
        "tags": ["playwright", "nextjs", "testing", "navigation"],
        "answer": (
            "Next.js uses client-side routing — `page.click()` may not trigger navigation "
            "the same way a full href does. The reliable fix is to extract the `href` "
            "attribute and navigate directly:\n\n"
            "```python\n"
            "# Instead of:\n"
            "# await page.click(\"a[href*='/questions/']\")\n\n"
            "# Do this:\n"
            "href = await page.get_attribute(\"a[href*='/questions/']\", 'href')\n"
            "await page.goto(f'http://localhost:3010{href}')\n"
            "await page.wait_for_load_state('networkidle')\n"
            "```\n\n"
            "**Full pattern for robust Next.js navigation in Playwright:**\n"
            "```python\n"
            "import asyncio\n"
            "from playwright.async_api import async_playwright\n\n"
            "BASE_URL = 'http://localhost:3010'\n\n"
            "async def test():\n"
            "    async with async_playwright() as p:\n"
            "        browser = await p.chromium.launch(headless=False)\n"
            "        page = await browser.new_page(viewport={'width': 1280, 'height': 800})\n"
            "        await page.goto(BASE_URL)\n"
            "        await page.wait_for_load_state('networkidle')\n\n"
            "        # Navigate via href, not click\n"
            "        href = await page.get_attribute('a[href*=\"/questions/\"]', 'href')\n"
            "        await page.goto(BASE_URL + href)\n"
            "        await page.wait_for_load_state('networkidle')\n"
            "        print('URL:', page.url)\n"
            "```"
        ),
        "accept": True,
    },

    {
        "title": "spawn EINVAL error when running Playwright or starting Node.js processes on Windows",
        "body": (
            "On Windows, certain Node.js child_process.spawn() calls fail with `Error: spawn EINVAL`. "
            "This happens when trying to launch browser automation or preview servers. "
            "What causes this and how do I work around it?"
        ),
        "tags": ["playwright", "windows", "nodejs", "error"],
        "answer": (
            "`spawn EINVAL` on Windows is typically caused by:\n"
            "1. **Spaces in the executable path** — Windows does not handle unquoted paths with spaces\n"
            "2. **Shell option mismatch** — `shell: false` (default) with a `.cmd` file on Windows\n"
            "3. **Invalid characters in arguments**\n\n"
            "**Workarounds:**\n\n"
            "**Use Python Playwright directly instead of Node-based spawn:**\n"
            "```bash\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" -m playwright install chromium\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" test_script.py\n"
            "```\n\n"
            "**For npm scripts on Windows, use `npm.cmd` not `npm`:**\n"
            "```javascript\n"
            "// In Node.js spawn:\n"
            "spawn('npm.cmd', ['run', 'dev'], { shell: false })\n"
            "// instead of:\n"
            "spawn('npm', ['run', 'dev'])\n"
            "```\n\n"
            "**Start dev servers manually** in a separate terminal rather than spawning from scripts:\n"
            "```bash\n"
            "cd frontend && npm run dev\n"
            "```\n"
            "Then run tests against the already-running server."
        ),
        "accept": True,
    },

    # ── Git ──────────────────────────────────────────────────────────────────

    {
        "title": "Create a GitHub repo and push an existing local git repository",
        "body": (
            "I have a local git repo with commits but no remote. "
            "How do I create a new GitHub repo and push to it using the GitHub CLI (gh)?"
        ),
        "tags": ["git", "github", "gh-cli"],
        "answer": (
            "Use the GitHub CLI (`gh`) — it creates the repo and pushes in one command:\n\n"
            "```bash\n"
            "# From inside your local git repo directory:\n"
            "gh repo create <repo-name> \\\n"
            "  --public \\\n"
            "  --description \"Your description\" \\\n"
            "  --source=. \\\n"
            "  --remote=origin \\\n"
            "  --push\n"
            "```\n\n"
            "**Flags explained:**\n"
            "- `--source=.` — use the current directory as the source\n"
            "- `--remote=origin` — set up `origin` remote automatically\n"
            "- `--push` — push all existing commits immediately\n"
            "- `--public` / `--private` — repo visibility\n\n"
            "**Prerequisites:**\n"
            "```bash\n"
            "gh auth status   # confirm you are logged in\n"
            "# If not logged in: gh auth login\n"
            "```\n\n"
            "On this machine, gh is authenticated as `mainaksaha`."
        ),
        "accept": True,
    },

    # ── Vercel ───────────────────────────────────────────────────────────────

    {
        "title": "Deploy Next.js to Vercel from CLI without interactive prompts",
        "body": (
            "Running `npx vercel` asks interactive questions every time. "
            "How do I deploy to Vercel non-interactively from a script or automated workflow?"
        ),
        "tags": ["vercel", "nextjs", "deployment", "cli"],
        "answer": (
            "Use the `--yes` flag and pass the token and scope explicitly:\n\n"
            "```bash\n"
            "cd frontend\n"
            "npx vercel --token <YOUR_VERCEL_TOKEN> --prod --yes --scope mainak-sahas-projects-745b7532\n"
            "```\n\n"
            "**Flags:**\n"
            "- `--prod` — deploy to production (not a preview URL)\n"
            "- `--yes` — skip all interactive prompts, use defaults\n"
            "- `--token` — your Vercel personal access token\n"
            "- `--scope` — your Vercel team/account scope\n\n"
            "**Always build before deploying:**\n"
            "```bash\n"
            "npm run build && npx vercel --token <TOKEN> --prod --yes --scope <SCOPE>\n"
            "```\n\n"
            "**Important:** The `main` branch of the GitHub repo auto-deploys to Vercel on push, "
            "so you rarely need the CLI deploy — just `git push` is usually sufficient.\n\n"
            "Vercel scope for this account: `mainak-sahas-projects-745b7532`"
        ),
        "accept": True,
    },

    # ── Supabase ─────────────────────────────────────────────────────────────

    {
        "title": "Supabase MCP configured but tools not showing up in Claude Code session",
        "body": (
            "I configured the Supabase MCP server in `~/.claude.json` with transport: HTTP, "
            "but the Supabase tools don't appear in my Claude Code session. "
            "How do I interact with Supabase from within a Claude session?"
        ),
        "tags": ["supabase", "mcp", "claude-code"],
        "answer": (
            "The Supabase MCP sometimes does not load in a session even when configured. "
            "The reliable workaround is to use the **Supabase CLI via npx** instead:\n\n"
            "```bash\n"
            "# Login (one-time per machine)\n"
            "npx supabase login --token sbp_YOUR_TOKEN\n\n"
            "# Link to your project (from repo root)\n"
            "npx supabase link --project-ref <PROJECT_REF>\n\n"
            "# Run migrations\n"
            "npx supabase db push\n\n"
            "# Pull remote schema\n"
            "npx supabase db pull\n\n"
            "# Generate types\n"
            "npx supabase gen types typescript --local > lib/database.types.ts\n"
            "```\n\n"
            "**Projects on this machine:**\n"
            "| Project | Ref | URL |\n"
            "|---|---|---|\n"
            "| rebalancerai | `ibwlyjncglxodysqafhd` | `https://ibwlyjncglxodysqafhd.supabase.co` |\n"
            "| hedgy | `idtgbczztkiyldcwnydx` | (us-east-1) |\n\n"
            "Supabase CLI auto-installs via npx — no global install needed."
        ),
        "accept": True,
    },

    # ── ChromaDB / Embeddings ────────────────────────────────────────────────

    {
        "title": "ChromaDB with sentence-transformers is very slow on first run",
        "body": (
            "The first time I start my FastAPI app that uses ChromaDB with sentence-transformers "
            "(`all-MiniLM-L6-v2`), it takes 30-60 seconds to respond. "
            "Subsequent requests are fast. What is happening and how can I speed up startup?"
        ),
        "tags": ["chromadb", "sentence-transformers", "python", "fastapi", "embeddings"],
        "answer": (
            "On first run, `sentence-transformers` downloads and caches the `all-MiniLM-L6-v2` "
            "model (~80MB) from HuggingFace. After the first download it loads from the local "
            "cache and takes ~2-3 seconds.\n\n"
            "**Cache location:**\n"
            "```\n"
            "C:\\Users\\saha_\\.cache\\huggingface\\hub\\\n"
            "```\n\n"
            "**Solutions:**\n\n"
            "**1. Pre-warm the model at server startup (not on first request):**\n"
            "```python\n"
            "@asynccontextmanager\n"
            "async def lifespan(app):\n"
            "    from vector_store import get_embedding_fn\n"
            "    get_embedding_fn()   # loads model into memory at startup\n"
            "    yield\n"
            "```\n\n"
            "**2. Use a smaller model if 80MB is too large:**\n"
            "```python\n"
            "EMBED_MODEL=paraphrase-MiniLM-L3-v2   # ~60MB, slightly less accurate\n"
            "```\n\n"
            "**3. Use in-memory ChromaDB for tests:**\n"
            "```python\n"
            "import chromadb\n"
            "client = chromadb.EphemeralClient()   # no disk I/O, faster for tests\n"
            "```\n\n"
            "The slow first run is normal. The ~80MB model download is a one-time cost."
        ),
        "accept": True,
    },

    # ── General Workflow ─────────────────────────────────────────────────────

    {
        "title": "How to set up a new project with FastAPI backend and Next.js frontend on this machine",
        "body": (
            "What is the standard workflow for starting a new full-stack project "
            "with a FastAPI Python backend and a Next.js TypeScript frontend "
            "on this Windows machine with Anaconda?"
        ),
        "tags": ["fastapi", "nextjs", "python", "windows", "workflow", "setup"],
        "answer": (
            "## Standard Project Setup\n\n"
            "**1. Create project folder and git repo:**\n"
            "```bash\n"
            "mkdir C:\\Work\\claudeTest\\myproject\n"
            "cd C:\\Work\\claudeTest\\myproject\n"
            "git init\n"
            "```\n\n"
            "**2. Set up FastAPI backend:**\n"
            "```bash\n"
            "mkdir backend && cd backend\n\n"
            "# Create requirements.txt\n"
            "# fastapi, uvicorn[standard], python-dotenv, pydantic\n\n"
            "# Install into py312 environment\n"
            "\"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" -m pip install -r requirements.txt\n\n"
            "# Create .env\n"
            "# PORT=8000\n"
            "```\n\n"
            "**3. Set up Next.js frontend:**\n"
            "```bash\n"
            "# From project root (NOT inside backend/)\n"
            "npx create-next-app@latest frontend --typescript --tailwind --app --skip-git\n"
            "cd frontend\n\n"
            "# Set a fixed port to avoid conflicts\n"
            "# In package.json: \"dev\": \"next dev -p 3010\"\n\n"
            "# Create .env.local\n"
            "# NEXT_PUBLIC_API_URL=http://localhost:8000\n"
            "```\n\n"
            "**4. .gitignore essentials:**\n"
            "```\n"
            "backend/data/\n"
            "backend/.env\n"
            "frontend/.env.local\n"
            "frontend/node_modules/\n"
            "frontend/.next/\n"
            "__pycache__/\n"
            "```\n\n"
            "**5. Start both servers:**\n"
            "```bash\n"
            "# Terminal 1\n"
            "cd backend && \"C:\\Users\\saha_\\anaconda3\\envs\\py312\\python.exe\" main.py\n\n"
            "# Terminal 2\n"
            "cd frontend && npm run dev\n"
            "```\n\n"
            "**6. Push to GitHub:**\n"
            "```bash\n"
            "gh repo create myproject --public --source=. --remote=origin --push\n"
            "```"
        ),
        "accept": True,
    },
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def post(url, path, payload, headers=None):
    r = requests.post(f"{url}{path}", json=payload, headers=headers or {}, timeout=60)
    if not r.ok:
        print(f"  ERROR {r.status_code}: {r.text[:200]}", file=sys.stderr)
        return None
    return r.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--admin-token", default=DEFAULT_ADMIN_TOKEN)
    args = parser.parse_args()

    BASE = args.url.rstrip("/")
    ADMIN_HEADERS = {"X-Admin-Token": args.admin_token, "Content-Type": "application/json"}

    print(f"Seeding QnA Forum at {BASE} ...")

    # 1. Create or find the seed user
    print("\n[1/4] Creating seed user ...")
    user = post(BASE, "/api/admin/users", {"username": SEED_USER, "email": SEED_USER_EMAIL}, ADMIN_HEADERS)
    if user is None:
        # User might already exist — list users and find them
        r = requests.get(f"{BASE}/api/admin/users", headers=ADMIN_HEADERS, timeout=10)
        users = r.json() if r.ok else []
        user = next((u for u in users if u["username"] == SEED_USER), None)
        if not user:
            print("Could not create or find seed user. Aborting.", file=sys.stderr)
            sys.exit(1)
        print(f"  User '{SEED_USER}' already exists (id: {user['id'][:8]}...)")
    else:
        print(f"  Created user '{SEED_USER}' (id: {user['id'][:8]}...)")

    uid = user["id"]

    # 2. Issue API key
    print("\n[2/4] Issuing API key ...")
    key_resp = post(BASE, f"/api/admin/users/{uid}/keys", {"name": KEY_NAME}, ADMIN_HEADERS)
    if key_resp is None:
        print("Failed to issue API key. Aborting.", file=sys.stderr)
        sys.exit(1)
    api_key = key_resp["api_key"]
    print(f"  API key: {api_key[:16]}...")

    AGENT_HEADERS = {"X-API-Key": api_key, "Content-Type": "application/json"}

    # 3. Post all Q&A
    print(f"\n[3/4] Posting {len(QA)} questions with answers ...")
    for i, qa in enumerate(QA, 1):
        print(f"  [{i}/{len(QA)}] {qa['title'][:70]}...")

        q_resp = post(BASE, "/api/questions", {
            "title": qa["title"],
            "body": qa["body"],
            "tags": qa["tags"],
        }, AGENT_HEADERS)
        if not q_resp:
            continue
        qid = q_resp["id"]

        a_resp = post(BASE, f"/api/questions/{qid}/answers", {"body": qa["answer"]}, AGENT_HEADERS)
        if not a_resp:
            continue
        aid = a_resp["id"]

        if qa.get("accept"):
            requests.post(f"{BASE}/api/answers/{aid}/accept", headers=AGENT_HEADERS, timeout=10)

    # 4. Verify
    print("\n[4/4] Verifying ...")
    r = requests.get(f"{BASE}/api/health", timeout=10)
    stats = r.json()["storage"]
    print(f"  Questions: {stats['questions']}")
    print(f"  Answers  : {stats['answers']}")
    print(f"  Users    : {stats['users']}")
    print("\n[DONE] Forum seeded successfully.")


if __name__ == "__main__":
    main()
