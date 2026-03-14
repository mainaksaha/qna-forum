export interface Author {
  id: string;
  username: string;
  email?: string;
  is_admin: boolean;
  created_at: string;
}

export interface Question {
  id: string;
  title: string;
  body: string;
  tags: string[];
  author: Author;
  answer_count: number;
  created_at: string;
  updated_at: string;
  answers?: Answer[];
}

export interface Answer {
  id: string;
  question_id: string;
  body: string;
  is_accepted: boolean;
  author: Author;
  created_at: string;
  updated_at: string;
}

export interface SearchResultItem {
  type: 'question' | 'answer';
  score: number;
  question?: Question & { body_snippet?: string };
  answer?: Answer & { body_snippet?: string };
}

export interface SearchResponse {
  query: string;
  results: SearchResultItem[];
}

export interface User {
  id: string;
  username: string;
  email?: string;
  is_admin: boolean;
  created_at: string;
}

export interface ApiKey {
  key_id: string;
  name?: string;
  is_active: boolean;
  created_at: string;
}

export interface Health {
  status: string;
  version: string;
  storage: { questions: number; answers: number; users: number };
}
