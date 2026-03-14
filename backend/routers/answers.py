from fastapi import APIRouter, Depends, HTTPException

from auth import get_current_user
from database import (
    get_conn, new_id, now_iso,
    get_answer_row, format_answer,
)
from models import AnswerCreate, AnswerUpdate
from vector_store import index_answer, delete_answer

router = APIRouter(tags=["answers"])


@router.post("/api/questions/{question_id}/answers", status_code=201)
def create_answer(
    question_id: str,
    payload: AnswerCreate,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        q = conn.execute("SELECT id FROM questions WHERE id = ?", (question_id,)).fetchone()
        if not q:
            raise HTTPException(status_code=404, detail="Question not found")

        aid = new_id()
        ts = now_iso()
        conn.execute(
            "INSERT INTO answers (id, question_id, author_id, body, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (aid, question_id, user["user_id"], payload.body, ts, ts),
        )
        conn.commit()
        index_answer(aid, question_id, payload.body, user["user_id"], ts)
        row = get_answer_row(conn, aid)
        return format_answer(row)
    finally:
        conn.close()


@router.put("/api/answers/{answer_id}")
def update_answer(
    answer_id: str,
    payload: AnswerUpdate,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM answers WHERE id = ?", (answer_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Answer not found")
        if row["author_id"] != user["user_id"]:
            raise HTTPException(status_code=403, detail="Not your answer")

        ts = now_iso()
        conn.execute(
            "UPDATE answers SET body=?, updated_at=? WHERE id=?",
            (payload.body, ts, answer_id),
        )
        conn.commit()
        index_answer(answer_id, row["question_id"], payload.body, user["user_id"], ts)
        updated = get_answer_row(conn, answer_id)
        return format_answer(updated)
    finally:
        conn.close()


@router.post("/api/answers/{answer_id}/accept")
def accept_answer(
    answer_id: str,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        a_row = conn.execute("SELECT * FROM answers WHERE id = ?", (answer_id,)).fetchone()
        if not a_row:
            raise HTTPException(status_code=404, detail="Answer not found")
        q_row = conn.execute("SELECT * FROM questions WHERE id = ?", (a_row["question_id"],)).fetchone()
        if q_row["author_id"] != user["user_id"]:
            raise HTTPException(status_code=403, detail="Only the question author can accept an answer")
        # Unaccept all others first
        conn.execute("UPDATE answers SET is_accepted=0 WHERE question_id=?", (a_row["question_id"],))
        conn.execute("UPDATE answers SET is_accepted=1 WHERE id=?", (answer_id,))
        conn.commit()
        updated = get_answer_row(conn, answer_id)
        return format_answer(updated)
    finally:
        conn.close()


@router.delete("/api/answers/{answer_id}", status_code=204)
def delete_answer_endpoint(
    answer_id: str,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM answers WHERE id = ?", (answer_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Answer not found")
        if row["author_id"] != user["user_id"] and not user["is_admin"]:
            raise HTTPException(status_code=403, detail="Not your answer")
        conn.execute("DELETE FROM answers WHERE id = ?", (answer_id,))
        conn.commit()
        delete_answer(answer_id)
    finally:
        conn.close()
