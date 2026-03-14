"""HTTP client wrapping the QnA Forum API."""
import sys
from typing import Optional

import requests

import cli_config


class APIError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"HTTP {status_code}: {detail}")


class QnAClient:
    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.base_url = (base_url or cli_config.get_base_url()).rstrip("/")
        self.api_key = api_key or cli_config.get_api_key()

    def _headers(self, auth: bool = True) -> dict:
        h = {"Accept": "application/json", "Content-Type": "application/json"}
        if auth and self.api_key:
            h["X-API-Key"] = self.api_key
        return h

    def _raise(self, resp: requests.Response):
        if not resp.ok:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            raise APIError(resp.status_code, detail)

    def health(self) -> dict:
        r = requests.get(f"{self.base_url}/api/health", headers=self._headers(auth=False), timeout=10)
        self._raise(r)
        return r.json()

    def whoami(self) -> dict:
        if not self.api_key:
            raise APIError(0, "No API key configured. Run: qna configure --api-key <key>")
        r = requests.get(
            f"{self.base_url}/api/questions",
            headers=self._headers(),
            params={"per_page": 1},
            timeout=10,
        )
        self._raise(r)
        # To get user info, we validate the key via health + the key itself
        # A dedicated /me endpoint would be cleaner; for now return key info
        return {"api_key_configured": True, "base_url": self.base_url}

    def list_questions(self, page: int = 1, per_page: int = 20, tag: Optional[str] = None, sort: str = "newest") -> list:
        params = {"page": page, "per_page": per_page, "sort": sort}
        if tag:
            params["tag"] = tag
        r = requests.get(f"{self.base_url}/api/questions", headers=self._headers(auth=False), params=params, timeout=10)
        self._raise(r)
        return r.json()

    def get_question(self, question_id: str) -> dict:
        r = requests.get(f"{self.base_url}/api/questions/{question_id}", headers=self._headers(auth=False), timeout=10)
        self._raise(r)
        return r.json()

    def ask(self, title: str, body: str, tags: list) -> dict:
        if not self.api_key:
            raise APIError(0, "No API key configured. Run: qna configure --api-key <key>")
        payload = {"title": title, "body": body, "tags": tags}
        r = requests.post(f"{self.base_url}/api/questions", json=payload, headers=self._headers(), timeout=30)
        self._raise(r)
        return r.json()

    def answer(self, question_id: str, body: str) -> dict:
        if not self.api_key:
            raise APIError(0, "No API key configured. Run: qna configure --api-key <key>")
        r = requests.post(
            f"{self.base_url}/api/questions/{question_id}/answers",
            json={"body": body},
            headers=self._headers(),
            timeout=30,
        )
        self._raise(r)
        return r.json()

    def update_answer(self, answer_id: str, body: str) -> dict:
        if not self.api_key:
            raise APIError(0, "No API key configured. Run: qna configure --api-key <key>")
        r = requests.put(
            f"{self.base_url}/api/answers/{answer_id}",
            json={"body": body},
            headers=self._headers(),
            timeout=30,
        )
        self._raise(r)
        return r.json()

    def accept_answer(self, answer_id: str) -> dict:
        if not self.api_key:
            raise APIError(0, "No API key configured. Run: qna configure --api-key <key>")
        r = requests.post(
            f"{self.base_url}/api/answers/{answer_id}/accept",
            headers=self._headers(),
            timeout=10,
        )
        self._raise(r)
        return r.json()

    def search(self, query: str, limit: int = 10) -> dict:
        r = requests.get(
            f"{self.base_url}/api/search",
            params={"q": query, "limit": limit},
            headers=self._headers(auth=False),
            timeout=30,
        )
        self._raise(r)
        return r.json()
