import hashlib
from fastapi import Header, HTTPException

from config import ADMIN_TOKEN
from database import get_conn


def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def get_current_user(x_api_key: str = Header(..., description="User API key")):
    key_hash = hash_key(x_api_key)
    conn = get_conn()
    try:
        row = conn.execute(
            """SELECT k.id AS key_id, k.user_id, u.username, u.email, u.is_admin
               FROM api_keys k
               JOIN users u ON k.user_id = u.id
               WHERE k.key_hash = ? AND k.is_active = 1""",
            (key_hash,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid or inactive API key")
        return dict(row)
    finally:
        conn.close()


def get_admin(x_admin_token: str = Header(..., description="Admin token")):
    if x_admin_token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return True
