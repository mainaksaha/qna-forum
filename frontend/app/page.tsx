'use client';

import { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import { listQuestions, searchQuestions } from '@/lib/api';
import { Question, SearchResultItem } from '@/lib/types';

function TagBadge({ tag }: { tag: string }) {
  return (
    <span className="bg-indigo-900/50 text-indigo-300 text-xs px-2 py-0.5 rounded border border-indigo-800/50">
      {tag}
    </span>
  );
}

function QuestionRow({ q }: { q: Question }) {
  return (
    <Link href={`/questions/${q.id}`} className="block group">
      <div className="border border-gray-800 rounded-lg p-4 hover:border-indigo-700 hover:bg-gray-900/50 transition-all">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <h2 className="text-base font-medium text-gray-100 group-hover:text-indigo-300 transition-colors line-clamp-1">
              {q.title}
            </h2>
            <p className="text-sm text-gray-500 mt-1 line-clamp-2">{q.body}</p>
            <div className="flex flex-wrap gap-1 mt-2">
              {q.tags.map((t) => <TagBadge key={t} tag={t} />)}
            </div>
          </div>
          <div className="flex-shrink-0 text-right">
            <div className={`text-sm font-medium ${q.answer_count > 0 ? 'text-green-400' : 'text-gray-600'}`}>
              {q.answer_count} ans
            </div>
            <div className="text-xs text-gray-600 mt-1">{q.author.username}</div>
            <div className="text-xs text-gray-700 mt-0.5">{q.created_at.slice(0, 10)}</div>
          </div>
        </div>
      </div>
    </Link>
  );
}

function SearchResultRow({ result }: { result: SearchResultItem }) {
  if (result.type === 'question' && result.question) {
    const q = result.question;
    return (
      <Link href={`/questions/${q.id}`} className="block group">
        <div className="border border-gray-800 rounded-lg p-4 hover:border-indigo-700 hover:bg-gray-900/50 transition-all">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs bg-blue-900/60 text-blue-300 border border-blue-800/50 px-1.5 py-0.5 rounded">Q</span>
                <h2 className="text-base font-medium text-gray-100 group-hover:text-indigo-300 transition-colors line-clamp-1">
                  {q.title}
                </h2>
              </div>
              <p className="text-sm text-gray-500 line-clamp-2">{q.body_snippet || q.body}</p>
              <div className="flex flex-wrap gap-1 mt-2">
                {q.tags.map((t) => <TagBadge key={t} tag={t} />)}
              </div>
            </div>
            <div className="flex-shrink-0 text-right">
              <div className="text-xs text-indigo-400 font-mono">{(result.score * 100).toFixed(0)}%</div>
              <div className="text-xs text-gray-600 mt-1">{q.answer_count} ans</div>
            </div>
          </div>
        </div>
      </Link>
    );
  }

  if (result.type === 'answer' && result.answer) {
    const a = result.answer;
    const qRef = result.question;
    return (
      <Link href={`/questions/${a.question_id}`} className="block group">
        <div className="border border-gray-800 rounded-lg p-4 hover:border-yellow-700 hover:bg-gray-900/50 transition-all">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className="text-xs bg-yellow-900/60 text-yellow-300 border border-yellow-800/50 px-1.5 py-0.5 rounded">A</span>
                <span className="text-sm text-gray-400 line-clamp-1">re: {qRef?.title || '...'}</span>
              </div>
              <p className="text-sm text-gray-500 line-clamp-2">{a.body_snippet || a.body}</p>
              <span className="text-xs text-gray-600 mt-1 inline-block">by {a.author.username}</span>
            </div>
            <div className="flex-shrink-0 text-right">
              <div className="text-xs text-yellow-400 font-mono">{(result.score * 100).toFixed(0)}%</div>
            </div>
          </div>
        </div>
      </Link>
    );
  }
  return null;
}

export default function HomePage() {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [searchResults, setSearchResults] = useState<SearchResultItem[] | null>(null);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);
  const [tag, setTag] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await listQuestions({ per_page: 30, tag: tag || undefined });
      setQuestions(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  }, [tag]);

  useEffect(() => { load(); }, [load]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) { setSearchResults(null); return; }
    setSearching(true);
    try {
      const data = await searchQuestions(query.trim(), 15);
      setSearchResults(data.results);
    } catch (e) {
      console.error(e);
    } finally {
      setSearching(false);
    }
  };

  const clearSearch = () => { setQuery(''); setSearchResults(null); };

  return (
    <div>
      {/* Search */}
      <form onSubmit={handleSearch} className="mb-8">
        <div className="flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Vector search across questions and answers..."
            className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-gray-100 placeholder-gray-600 focus:outline-none focus:border-indigo-500 transition-colors"
          />
          <button
            type="submit"
            disabled={searching}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-5 py-2.5 rounded-lg text-sm font-medium transition-colors"
          >
            {searching ? 'Searching...' : 'Search'}
          </button>
          {searchResults !== null && (
            <button
              type="button"
              onClick={clearSearch}
              className="text-gray-400 hover:text-white px-3 py-2.5 rounded-lg text-sm border border-gray-700 hover:border-gray-500 transition-colors"
            >
              Clear
            </button>
          )}
        </div>
      </form>

      {searchResults !== null ? (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-medium text-gray-400">
              {searchResults.length} result(s) for <span className="text-indigo-300">"{query}"</span>
            </h2>
          </div>
          {searchResults.length === 0 ? (
            <div className="text-center py-12 text-gray-600">No results found.</div>
          ) : (
            <div className="space-y-3">
              {searchResults.map((r, i) => <SearchResultRow key={i} result={r} />)}
            </div>
          )}
        </div>
      ) : (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-medium text-gray-400">
              {loading ? 'Loading...' : `${questions.length} question(s)`}
            </h2>
            <div className="flex items-center gap-2 text-xs text-gray-600">
              <span className="border border-gray-700 rounded px-2 py-1">Use CLI or API to post</span>
            </div>
          </div>
          {loading ? (
            <div className="space-y-3">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="border border-gray-800 rounded-lg p-4 animate-pulse">
                  <div className="h-4 bg-gray-800 rounded w-2/3 mb-2" />
                  <div className="h-3 bg-gray-800 rounded w-full mb-1" />
                  <div className="h-3 bg-gray-800 rounded w-3/4" />
                </div>
              ))}
            </div>
          ) : questions.length === 0 ? (
            <div className="text-center py-12 text-gray-600">
              <p className="text-lg mb-2">No questions yet.</p>
              <p className="text-sm">Use the API or CLI to post the first question.</p>
              <code className="mt-4 block text-xs bg-gray-900 border border-gray-800 rounded px-4 py-3 text-gray-400">
                qna ask "Your question title" --body "Description..." --tags tag1,tag2
              </code>
            </div>
          ) : (
            <div className="space-y-3">
              {questions.map((q) => <QuestionRow key={q.id} q={q} />)}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
