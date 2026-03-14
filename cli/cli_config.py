"""Manages ~/.qna/config.json"""
import json
from pathlib import Path
from typing import Optional

CONFIG_DIR = Path.home() / ".qna"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_BASE_URL = "http://localhost:8000"


def load() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            return {}
    return {}


def save(cfg: dict):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2))


def get_base_url() -> str:
    return load().get("base_url", DEFAULT_BASE_URL)


def get_api_key() -> Optional[str]:
    return load().get("api_key")


def set_config(base_url: Optional[str] = None, api_key: Optional[str] = None):
    cfg = load()
    if base_url:
        cfg["base_url"] = base_url
    if api_key:
        cfg["api_key"] = api_key
    save(cfg)
