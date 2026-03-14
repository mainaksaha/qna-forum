from fastapi import APIRouter, Query

from database import get_conn, get_question_row, format_question, get_answer_row, format_answer
from models import SearchResponse
from vector_store import search as vs_search

router = APIRouter(tags=["search"])


@router.get("/api/search")
def search(
    q: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
):
    raw_results = vs_search(q, limit=limit)
    conn = get_conn()
    try:
        results = []
        seen_questions = set()

        for r in raw_results:
            if r["type"] == "question":
                qid = r["id"]
                if qid in seen_questions:
                    continue
                seen_questions.add(qid)
                row = get_question_row(conn, qid)
                if row:
                    q_data = format_question(row)
                    # Trim body to snippet for search results
                    q_data["body_snippet"] = q_data["body"][:300] + ("..." if len(q_data["body"]) > 300 else "")
                    results.append({"type": "question", "score": r["score"], "question": q_data})

            elif r["type"] == "answer":
                aid = r["id"]
                row = get_answer_row(conn, aid)
                if row:
                    a_data = format_answer(row)
                    a_data["body_snippet"] = a_data["body"][:300] + ("..." if len(a_data["body"]) > 300 else "")
                    # Attach parent question summary
                    q_row = get_question_row(conn, a_data["question_id"])
                    if q_row:
                        q_summary = {"id": q_row["id"], "title": q_row["title"]}
                    else:
                        q_summary = {"id": a_data["question_id"], "title": ""}
                    # Avoid duplicate questions in results
                    if a_data["question_id"] not in seen_questions:
                        results.append({
                            "type": "answer",
                            "score": r["score"],
                            "answer": a_data,
                            "question": q_summary,
                        })

        return {"query": q, "results": results}
    finally:
        conn.close()
