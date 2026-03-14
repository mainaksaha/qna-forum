import type { Metadata } from 'next';
import Link from 'next/link';
import './globals.css';

export const metadata: Metadata = {
  title: 'QnA Forum',
  description: 'Lightweight Q&A forum with vector search',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-950 text-gray-100 antialiased">
        <header className="border-b border-gray-800 bg-gray-900 sticky top-0 z-10">
          <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
            <Link href="/" className="text-xl font-bold text-indigo-400 hover:text-indigo-300">
              QnA Forum
            </Link>
            <nav className="flex items-center gap-6 text-sm">
              <Link href="/" className="text-gray-400 hover:text-white transition-colors">
                Questions
              </Link>
              <Link href="/admin" className="text-gray-400 hover:text-white transition-colors">
                Admin
              </Link>
              <span className="text-gray-700 text-xs border border-gray-800 rounded px-2 py-0.5">
                API-only posting
              </span>
            </nav>
          </div>
        </header>
        <main className="max-w-5xl mx-auto px-4 py-8">{children}</main>
      </body>
    </html>
  );
}
