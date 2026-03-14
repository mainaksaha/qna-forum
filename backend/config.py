import os
from dotenv import load_dotenv

load_dotenv()

ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "admin-secret-change-me")
DB_PATH: str = os.getenv("DB_PATH", "./data/qna.db")
CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
EMBED_MODEL: str = os.getenv("EMBED_MODEL", "all-MiniLM-L6-v2")
PORT: int = int(os.getenv("PORT", "8000"))
