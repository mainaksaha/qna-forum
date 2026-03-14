from typing import List, Optional, Any
from pydantic import BaseModel


class UserResponse(BaseModel):
    id: str
    username: str
    email: Optional[str]
    is_admin: bool
    created_at: str


class QuestionCreate(BaseModel):
    title: str
    body: str
    tags: List[str] = []


class QuestionUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    tags: Optional[List[str]] = None


class QuestionResponse(BaseModel):
    id: str
    title: str
    body: str
    tags: List[str]
    author: UserResponse
    answer_count: int
    created_at: str
    updated_at: str


class QuestionDetailResponse(QuestionResponse):
    answers: List[Any] = []


class AnswerCreate(BaseModel):
    body: str


class AnswerUpdate(BaseModel):
    body: str


class AnswerResponse(BaseModel):
    id: str
    question_id: str
    body: str
    is_accepted: bool
    author: UserResponse
    created_at: str
    updated_at: str


class SearchResult(BaseModel):
    type: str
    score: float
    question: Optional[dict] = None
    answer: Optional[dict] = None


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]


class UserCreate(BaseModel):
    username: str
    email: Optional[str] = None
    is_admin: bool = False


class ApiKeyCreate(BaseModel):
    name: str


class ApiKeyResponse(BaseModel):
    key_id: str
    name: Optional[str]
    is_active: bool
    created_at: str


class ApiKeyCreateResponse(BaseModel):
    key_id: str
    name: Optional[str]
    api_key: str
    warning: str


class HealthResponse(BaseModel):
    status: str
    version: str
    storage: dict
