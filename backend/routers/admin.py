import secrets
from fastapi import APIRouter, Depends, HTTPException

from auth import get_admin, hash_key
from database import get_conn, new_id, now_iso, format_user
from models import UserCreate, ApiKeyCreate

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users")
def list_users(_=Depends(get_admin)):
    conn = get_conn()
    try:
        rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [format_user(r) for r in rows]
    finally:
        conn.close()


@router.post("/users", status_code=201)
def create_user(payload: UserCreate, _=Depends(get_admin)):
    conn = get_conn()
    try:
        existing = conn.execute("SELECT id FROM users WHERE username = ?", (payload.username,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Username already exists")
        uid = new_id()
        ts = now_iso()
        conn.execute(
            "INSERT INTO users (id, username, email, is_admin, created_at) VALUES (?, ?, ?, ?, ?)",
            (uid, payload.username, payload.email, int(payload.is_admin), ts),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        return format_user(row)
    finally:
        conn.close()


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: str, _=Depends(get_admin)):
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="User not found")
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()


@router.get("/users/{user_id}/keys")
def list_user_keys(user_id: str, _=Depends(get_admin)):
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT id, name, is_active, created_at FROM api_keys WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        return [{"key_id": r["id"], "name": r["name"], "is_active": bool(r["is_active"]), "created_at": r["created_at"]} for r in rows]
    finally:
        conn.close()


@router.post("/users/{user_id}/keys", status_code=201)
def create_api_key(user_id: str, payload: ApiKeyCreate, _=Depends(get_admin)):
    conn = get_conn()
    try:
        user = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        raw_key = "qna_" + secrets.token_urlsafe(32)
        key_hash = hash_key(raw_key)
        kid = new_id()
        ts = now_iso()

        conn.execute(
            "INSERT INTO api_keys (id, user_id, key_hash, name, created_at) VALUES (?, ?, ?, ?, ?)",
            (kid, user_id, key_hash, payload.name, ts),
        )
        conn.commit()
        return {
            "key_id": kid,
            "name": payload.name,
            "api_key": raw_key,
            "warning": "Save this key now. It will not be shown again.",
        }
    finally:
        conn.close()


@router.delete("/keys/{key_id}", status_code=204)
def revoke_api_key(key_id: str, _=Depends(get_admin)):
    conn = get_conn()
    try:
        row = conn.execute("SELECT id FROM api_keys WHERE id = ?", (key_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="API key not found")
        conn.execute("UPDATE api_keys SET is_active = 0 WHERE id = ?", (key_id,))
        conn.commit()
    finally:
        conn.close()
