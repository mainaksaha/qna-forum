"""
Re-index all questions and answers from SQLite into ChromaDB.
Run this after switching embedding models (e.g. sentence-transformers -> OpenAI).

Usage (from backend/ directory):
    python reindex.py [--wipe]

    --wipe   Delete existing ChromaDB data before re-indexing (recommended
             when switching models, since old vectors are incompatible).
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

# Set working dir context for relative imports
sys.path.insert(0, str(Path(__file__).parent))

from config import DB_PATH, CHROMA_PERSIST_DIR, OPENAI_API_KEY
from database import get_conn, format_question, get_answers_for_question


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wipe", action="store_true",
                        help="Wipe ChromaDB before re-indexing (required when switching embedding models)")
    args = parser.parse_args()

    if not OPENAI_API_KEY:
        print("ERROR: OPENAI_API_KEY is not set in .env", file=sys.stderr)
        sys.exit(1)

    # Wipe old vectors
    if args.wipe and CHROMA_PERSIST_DIR:
        p = Path(CHROMA_PERSIST_DIR)
        if p.exists():
            print(f"[1/4] Wiping ChromaDB at {CHROMA_PERSIST_DIR} ...")
            shutil.rmtree(p)
            print("      Done.")
        else:
            print(f"[1/4] ChromaDB dir not found, skipping wipe.")
    else:
        print("[1/4] Skipping wipe (pass --wipe to clear old vectors).")

    # Load the new embedding function and ChromaDB client
    print("[2/4] Initialising ChromaDB with OpenAI embeddings ...")
    from vector_store import index_question, index_answer, _questions_col, _answers_col
    # Force initialisation
    _questions_col()
    _answers_col()
    print("      Connected.")

    # Read all data from SQLite
    print("[3/4] Re-indexing from SQLite ...")
    conn = get_conn()
    try:
        q_rows = conn.execute("""
            SELECT q.id, q.title, q.body, q.tags, q.author_id, q.created_at, q.updated_at,
                   u.username, u.email, u.is_admin, u.created_at AS user_created_at,
                   (SELECT COUNT(*) FROM answers a WHERE a.question_id = q.id) AS answer_count
            FROM questions q
            JOIN users u ON q.author_id = u.id
            ORDER BY q.created_at ASC
        """).fetchall()

        a_rows = conn.execute("""
            SELECT a.id, a.question_id, a.body, a.is_accepted, a.author_id, a.created_at, a.updated_at,
                   u.username, u.email, u.is_admin, u.created_at AS user_created_at
            FROM answers a
            JOIN users u ON a.author_id = u.id
            ORDER BY a.created_at ASC
        """).fetchall()
    finally:
        conn.close()

    print(f"      Found {len(q_rows)} questions and {len(a_rows)} answers.")

    # Index questions (batched to avoid too many API calls)
    q_ok = 0
    for i, row in enumerate(q_rows, 1):
        tags = json.loads(row["tags"]) if row["tags"] else []
        try:
            index_question(row["id"], row["title"], row["body"], tags, row["author_id"], row["created_at"])
            q_ok += 1
            if i % 5 == 0 or i == len(q_rows):
                print(f"      Questions: {i}/{len(q_rows)}")
        except Exception as e:
            print(f"      [WARN] Question {row['id'][:8]}: {e}", file=sys.stderr)

    # Index answers
    a_ok = 0
    for i, row in enumerate(a_rows, 1):
        try:
            index_answer(row["id"], row["question_id"], row["body"], row["author_id"], row["created_at"])
            a_ok += 1
            if i % 5 == 0 or i == len(a_rows):
                print(f"      Answers:   {i}/{len(a_rows)}")
        except Exception as e:
            print(f"      [WARN] Answer {row['id'][:8]}: {e}", file=sys.stderr)

    # Verify counts
    print("[4/4] Verifying ...")
    from vector_store import _questions_col as qcol, _answers_col as acol
    q_count = qcol().count()
    a_count = acol().count()
    print(f"      ChromaDB questions: {q_count}")
    print(f"      ChromaDB answers  : {a_count}")

    if q_count == len(q_rows) and a_count == len(a_rows):
        print("\n[DONE] Re-index complete. All vectors use OpenAI text-embedding-3-small.")
    else:
        print(f"\n[WARN] Counts don't match — expected {len(q_rows)} questions and {len(a_rows)} answers.")
        sys.exit(1)


if __name__ == "__main__":
    main()
