'use client';

import { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { getQuestion } from '@/lib/api';
import { Question, Answer } from '@/lib/types';

function TagBadge({ tag }: { tag: string }) {
  return (
    <span className="bg-indigo-900/50 text-indigo-300 text-xs px-2 py-0.5 rounded border border-indigo-800/50">
      {tag}
    </span>
  );
}

function AnswerCard({ answer, index }: { answer: Answer; index: number }) {
  return (
    <div
      className={`rounded-lg border p-5 ${
        answer.is_accepted ? 'border-green-700 bg-green-950/20' : 'border-gray-800 bg-gray-900/30'
      }`}
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-500 font-mono">#{index + 1}</span>
          {answer.is_accepted && (
            <span className="flex items-center gap-1 text-xs text-green-400 bg-green-900/40 border border-green-800/50 px-2 py-0.5 rounded">
              ✓ Accepted
            </span>
          )}
        </div>
        <div className="text-right text-xs text-gray-600">
          <span className="text-gray-400">{answer.author.username}</span>
          &nbsp;·&nbsp;{answer.created_at.slice(0, 10)}
          {answer.updated_at !== answer.created_at && (
            <span className="text-gray-700"> (edited)</span>
          )}
        </div>
      </div>
      <div className="prose text-sm">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{answer.body}</ReactMarkdown>
      </div>
      <div className="mt-2 text-xs text-gray-700 font-mono">id: {answer.id}</div>
    </div>
  );
}

export default function QuestionPage() {
  const { id } = useParams<{ id: string }>();
  const [question, setQuestion] = useState<Question | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    getQuestion(id)
      .then(setQuestion)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-7 bg-gray-800 rounded w-3/4" />
        <div className="h-4 bg-gray-800 rounded w-full" />
        <div className="h-4 bg-gray-800 rounded w-2/3" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-400 mb-4">{error}</p>
        <Link href="/" className="text-indigo-400 hover:underline text-sm">← Back to questions</Link>
      </div>
    );
  }

  if (!question) return null;

  return (
    <div>
      <Link href="/" className="text-indigo-400 hover:text-indigo-300 text-sm mb-6 inline-block">
        ← All questions
      </Link>

      {/* Question */}
      <div className="border border-gray-800 rounded-xl p-6 mb-8">
        <div className="flex items-start justify-between gap-4 mb-4">
          <h1 className="text-xl font-semibold text-gray-100 leading-tight">{question.title}</h1>
          <div className="flex-shrink-0 text-right text-xs text-gray-600">
            <div className="text-gray-400">{question.author.username}</div>
            <div className="mt-0.5">{question.created_at.slice(0, 10)}</div>
          </div>
        </div>
        {question.tags.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-4">
            {question.tags.map((t) => <TagBadge key={t} tag={t} />)}
          </div>
        )}
        <div className="prose text-sm border-t border-gray-800 pt-4">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{question.body}</ReactMarkdown>
        </div>
        <div className="mt-3 text-xs text-gray-700 font-mono">id: {question.id}</div>
      </div>

      {/* Answers */}
      <div>
        <h2 className="text-base font-medium text-gray-300 mb-4">
          {(question.answers?.length ?? 0) === 0
            ? 'No answers yet'
            : `${question.answers?.length} answer${question.answers!.length !== 1 ? 's' : ''}`}
        </h2>

        {question.answers && question.answers.length > 0 ? (
          <div className="space-y-4">
            {question.answers.map((a, i) => (
              <AnswerCard key={a.id} answer={a} index={i} />
            ))}
          </div>
        ) : (
          <div className="text-center py-8 border border-dashed border-gray-800 rounded-lg text-gray-600 text-sm">
            <p>No answers yet. Be the first to answer via the API or CLI.</p>
            <code className="mt-3 block text-xs bg-gray-900 border border-gray-800 rounded px-4 py-2 text-gray-500 max-w-lg mx-auto">
              qna answer {question.id.slice(0, 8)} --body "Your answer here..."
            </code>
          </div>
        )}
      </div>
    </div>
  );
}
