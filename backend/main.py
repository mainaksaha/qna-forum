import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from auth import get_current_user
from config import ADMIN_TOKEN, PORT
from database import init_db, get_conn, new_id, now_iso  # noqa: F401
from routers import questions, answers, search, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    _ensure_demo_setup()
    yield
    # Shutdown (nothing to clean up)


def _ensure_demo_setup():
    """Create a default admin user on first run so there's something to work with."""
    conn = get_conn()
    try:
        existing = conn.execute("SELECT id FROM users WHERE is_admin = 1").fetchone()
        if not existing:
            uid = new_id()
            ts = now_iso()
            conn.execute(
                "INSERT INTO users (id, username, email, is_admin, created_at) VALUES (?, ?, ?, 1, ?)",
                (uid, "admin", "admin@local", ts),
            )
            conn.commit()
            print("[OK] Created default admin user: 'admin'")
            print(f"     Admin token: {ADMIN_TOKEN}")
    finally:
        conn.close()


app = FastAPI(
    title="QnA Forum API",
    version="1.0.0",
    description="Lightweight Q&A forum with vector search. Interact via API key.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(questions.router)
app.include_router(answers.router)
app.include_router(search.router)
app.include_router(admin.router)

# Serve the plain-HTML UI from the ui/ directory next to backend/
_UI_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui"))


@app.get("/", include_in_schema=False)
def root():
    """Redirect / to the main index page."""
    return FileResponse(os.path.join(_UI_DIR, "index.html"))


@app.get("/api/me")
def me(user: dict = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user["user_id"],)).fetchone()
        if not row:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="User not found")
        return {
            "user_id": row["id"],
            "username": row["username"],
            "email": row["email"],
            "is_admin": bool(row["is_admin"]),
            "created_at": row["created_at"],
        }
    finally:
        conn.close()


@app.get("/api/health")
def health():
    conn = get_conn()
    try:
        q_count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        a_count = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
        u_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()

    return {
        "status": "ok",
        "version": "1.0.0",
        "storage": {
            "questions": q_count,
            "answers": a_count,
            "users": u_count,
        },
    }


# Mount static UI files — must come AFTER all API routes so /api/* takes priority
if os.path.isdir(_UI_DIR):
    app.mount("/", StaticFiles(directory=_UI_DIR, html=True), name="ui")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=True)
