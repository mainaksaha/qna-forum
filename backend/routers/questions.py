import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from auth import get_current_user
from database import (
    get_conn, new_id, now_iso,
    get_question_row, format_question, get_answers_for_question,
)
from models import QuestionCreate, QuestionUpdate, QuestionResponse, QuestionDetailResponse
from vector_store import index_question, delete_question

router = APIRouter(prefix="/api/questions", tags=["questions"])


@router.get("", response_model=list)
def list_questions(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    tag: Optional[str] = Query(None),
    sort: str = Query("newest", pattern="^(newest|oldest)$"),
):
    offset = (page - 1) * per_page
    order = "DESC" if sort == "newest" else "ASC"
    conn = get_conn()
    try:
        if tag:
            rows = conn.execute(f"""
                SELECT q.id, q.title, q.body, q.tags, q.author_id, q.created_at, q.updated_at,
                       u.username, u.email, u.is_admin, u.created_at AS user_created_at,
                       (SELECT COUNT(*) FROM answers a WHERE a.question_id = q.id) AS answer_count
                FROM questions q
                JOIN users u ON q.author_id = u.id
                WHERE EXISTS (SELECT 1 FROM json_each(q.tags) WHERE json_each.value = ?)
                ORDER BY q.created_at {order}
                LIMIT ? OFFSET ?
            """, (tag, per_page, offset)).fetchall()
        else:
            rows = conn.execute(f"""
                SELECT q.id, q.title, q.body, q.tags, q.author_id, q.created_at, q.updated_at,
                       u.username, u.email, u.is_admin, u.created_at AS user_created_at,
                       (SELECT COUNT(*) FROM answers a WHERE a.question_id = q.id) AS answer_count
                FROM questions q
                JOIN users u ON q.author_id = u.id
                ORDER BY q.created_at {order}
                LIMIT ? OFFSET ?
            """, (per_page, offset)).fetchall()
        return [format_question(r) for r in rows]
    finally:
        conn.close()


@router.get("/{question_id}")
def get_question(question_id: str):
    conn = get_conn()
    try:
        row = get_question_row(conn, question_id)
        if not row:
            raise HTTPException(status_code=404, detail="Question not found")
        answers = get_answers_for_question(conn, question_id)
        return format_question(row, answers=answers)
    finally:
        conn.close()


@router.post("", status_code=201)
def create_question(
    payload: QuestionCreate,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        qid = new_id()
        ts = now_iso()
        conn.execute(
            "INSERT INTO questions (id, author_id, title, body, tags, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (qid, user["user_id"], payload.title, payload.body, json.dumps(payload.tags), ts, ts),
        )
        conn.commit()
        index_question(qid, payload.title, payload.body, payload.tags, user["user_id"], ts)
        row = get_question_row(conn, qid)
        return format_question(row, answers=[])
    finally:
        conn.close()


@router.put("/{question_id}")
def update_question(
    question_id: str,
    payload: QuestionUpdate,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Question not found")
        if row["author_id"] != user["user_id"]:
            raise HTTPException(status_code=403, detail="Not your question")

        title = payload.title if payload.title is not None else row["title"]
        body = payload.body if payload.body is not None else row["body"]
        tags = payload.tags if payload.tags is not None else json.loads(row["tags"])
        ts = now_iso()

        conn.execute(
            "UPDATE questions SET title=?, body=?, tags=?, updated_at=? WHERE id=?",
            (title, body, json.dumps(tags), ts, question_id),
        )
        conn.commit()
        index_question(question_id, title, body, tags, user["user_id"], ts)
        updated_row = get_question_row(conn, question_id)
        answers = get_answers_for_question(conn, question_id)
        return format_question(updated_row, answers=answers)
    finally:
        conn.close()


@router.delete("/{question_id}", status_code=204)
def delete_question_endpoint(
    question_id: str,
    user: dict = Depends(get_current_user),
):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Question not found")
        if row["author_id"] != user["user_id"] and not user["is_admin"]:
            raise HTTPException(status_code=403, detail="Not your question")
        conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        conn.commit()
        delete_question(question_id)
    finally:
        conn.close()
