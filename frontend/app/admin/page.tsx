'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  verifyAdmin, listUsers, createUser, deleteUser,
  listUserKeys, createApiKey, revokeApiKey,
} from '@/lib/api';
import { User, ApiKey } from '@/lib/types';

const TOKEN_KEY = 'qna_admin_token';

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <button onClick={copy} className="text-xs text-indigo-400 hover:text-indigo-300 ml-2">
      {copied ? '✓ copied' : 'copy'}
    </button>
  );
}

function UserKeys({
  token, user, onClose,
}: { token: string; user: User; onClose: () => void }) {
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [newKeyName, setNewKeyName] = useState('');
  const [newKey, setNewKey] = useState('');
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [err, setErr] = useState('');

  const reload = useCallback(async () => {
    setLoading(true);
    try { setKeys(await listUserKeys(token, user.id)); }
    catch (e: any) { setErr(e.message); }
    finally { setLoading(false); }
  }, [token, user.id]);

  useEffect(() => { reload(); }, [reload]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newKeyName.trim()) return;
    setCreating(true);
    try {
      const res = await createApiKey(token, user.id, newKeyName.trim());
      setNewKey(res.api_key);
      setNewKeyName('');
      reload();
    } catch (e: any) {
      setErr(e.message);
    } finally { setCreating(false); }
  };

  const handleRevoke = async (keyId: string) => {
    if (!confirm('Revoke this API key?')) return;
    try { await revokeApiKey(token, keyId); reload(); }
    catch (e: any) { setErr(e.message); }
  };

  return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-xl w-full max-w-lg">
        <div className="flex items-center justify-between p-5 border-b border-gray-800">
          <h3 className="font-medium text-gray-100">API Keys — {user.username}</h3>
          <button onClick={onClose} className="text-gray-500 hover:text-white">✕</button>
        </div>
        <div className="p-5 space-y-4">
          {err && <div className="text-red-400 text-sm">{err}</div>}
          {newKey && (
            <div className="bg-green-950/40 border border-green-800 rounded-lg p-4">
              <p className="text-xs text-green-400 mb-1 font-medium">New API Key — save now, shown once:</p>
              <code className="text-sm text-green-300 break-all">{newKey}</code>
              <CopyButton text={newKey} />
            </div>
          )}
          <form onSubmit={handleCreate} className="flex gap-2">
            <input
              value={newKeyName}
              onChange={(e) => setNewKeyName(e.target.value)}
              placeholder="Key name (e.g. my-agent)"
              className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-100 placeholder-gray-600 focus:outline-none focus:border-indigo-500"
            />
            <button
              type="submit"
              disabled={creating}
              className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-4 py-2 rounded text-sm"
            >
              {creating ? '...' : 'Issue Key'}
            </button>
          </form>
          {loading ? (
            <p className="text-gray-600 text-sm">Loading keys...</p>
          ) : keys.length === 0 ? (
            <p className="text-gray-600 text-sm">No API keys yet.</p>
          ) : (
            <ul className="space-y-2">
              {keys.map((k) => (
                <li key={k.key_id} className="flex items-center justify-between border border-gray-800 rounded px-3 py-2">
                  <div>
                    <span className="text-sm text-gray-200">{k.name || '(unnamed)'}</span>
                    <span className={`ml-2 text-xs ${k.is_active ? 'text-green-400' : 'text-red-400'}`}>
                      {k.is_active ? 'active' : 'revoked'}
                    </span>
                    <span className="text-xs text-gray-600 ml-2">{k.created_at.slice(0, 10)}</span>
                    <span className="text-xs text-gray-700 ml-2 font-mono">{k.key_id.slice(0, 8)}</span>
                  </div>
                  {k.is_active && (
                    <button
                      onClick={() => handleRevoke(k.key_id)}
                      className="text-xs text-red-500 hover:text-red-400"
                    >
                      Revoke
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}

export default function AdminPage() {
  const [token, setToken] = useState('');
  const [inputToken, setInputToken] = useState('');
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState('');
  const [newUsername, setNewUsername] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newIsAdmin, setNewIsAdmin] = useState(false);
  const [creating, setCreating] = useState(false);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);

  // Restore saved token on mount
  useEffect(() => {
    const saved = localStorage.getItem(TOKEN_KEY);
    if (saved) { setToken(saved); }
  }, []);

  const loadUsers = useCallback(async (tok: string) => {
    setLoading(true);
    setErr('');
    try {
      const data = await listUsers(tok);
      setUsers(data);
    } catch (e: any) {
      setErr(e.message);
      setToken('');
      localStorage.removeItem(TOKEN_KEY);
    } finally { setLoading(false); }
  }, []);

  useEffect(() => {
    if (token) loadUsers(token);
  }, [token, loadUsers]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputToken.trim()) return;
    setLoading(true);
    setErr('');
    try {
      await verifyAdmin(inputToken.trim());
      localStorage.setItem(TOKEN_KEY, inputToken.trim());
      setToken(inputToken.trim());
    } catch (e: any) {
      setErr('Invalid admin token');
    } finally { setLoading(false); }
  };

  const handleLogout = () => {
    localStorage.removeItem(TOKEN_KEY);
    setToken('');
    setUsers([]);
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUsername.trim()) return;
    setCreating(true);
    try {
      await createUser(token, { username: newUsername.trim(), email: newEmail.trim() || undefined, is_admin: newIsAdmin });
      setNewUsername(''); setNewEmail(''); setNewIsAdmin(false);
      loadUsers(token);
    } catch (e: any) { setErr(e.message); }
    finally { setCreating(false); }
  };

  const handleDeleteUser = async (userId: string, username: string) => {
    if (!confirm(`Delete user "${username}"? This removes all their API keys too.`)) return;
    try { await deleteUser(token, userId); loadUsers(token); }
    catch (e: any) { setErr(e.message); }
  };

  if (!token) {
    return (
      <div className="max-w-sm mx-auto mt-16">
        <h1 className="text-xl font-semibold text-gray-100 mb-6 text-center">Admin Login</h1>
        {err && <p className="text-red-400 text-sm mb-4 text-center">{err}</p>}
        <form onSubmit={handleLogin} className="space-y-3">
          <input
            type="password"
            value={inputToken}
            onChange={(e) => setInputToken(e.target.value)}
            placeholder="Admin token"
            className="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2.5 text-sm text-gray-100 placeholder-gray-600 focus:outline-none focus:border-indigo-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white py-2.5 rounded-lg text-sm font-medium"
          >
            {loading ? 'Verifying...' : 'Login'}
          </button>
        </form>
        <p className="text-xs text-gray-700 mt-4 text-center">
          Default token: <code className="text-gray-500">admin-secret-change-me</code>
        </p>
      </div>
    );
  }

  return (
    <div>
      {selectedUser && (
        <UserKeys token={token} user={selectedUser} onClose={() => setSelectedUser(null)} />
      )}

      <div className="flex items-center justify-between mb-8">
        <h1 className="text-xl font-semibold text-gray-100">Admin Panel</h1>
        <button onClick={handleLogout} className="text-sm text-gray-500 hover:text-white">
          Logout
        </button>
      </div>

      {err && <div className="text-red-400 text-sm mb-4">{err}</div>}

      {/* Create user */}
      <div className="border border-gray-800 rounded-xl p-5 mb-8">
        <h2 className="text-sm font-medium text-gray-300 mb-4">Add User</h2>
        <form onSubmit={handleCreateUser} className="flex flex-wrap gap-2 items-end">
          <div>
            <label className="text-xs text-gray-600 block mb-1">Username *</label>
            <input
              value={newUsername}
              onChange={(e) => setNewUsername(e.target.value)}
              placeholder="alice"
              className="bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-100 placeholder-gray-600 focus:outline-none focus:border-indigo-500 w-36"
            />
          </div>
          <div>
            <label className="text-xs text-gray-600 block mb-1">Email</label>
            <input
              type="email"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
              placeholder="alice@example.com"
              className="bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm text-gray-100 placeholder-gray-600 focus:outline-none focus:border-indigo-500 w-48"
            />
          </div>
          <div className="flex items-center gap-2 pb-1">
            <input
              type="checkbox"
              id="is-admin"
              checked={newIsAdmin}
              onChange={(e) => setNewIsAdmin(e.target.checked)}
              className="accent-indigo-500"
            />
            <label htmlFor="is-admin" className="text-sm text-gray-400">Admin</label>
          </div>
          <button
            type="submit"
            disabled={creating}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-4 py-2 rounded text-sm font-medium"
          >
            {creating ? '...' : 'Create User'}
          </button>
        </form>
      </div>

      {/* Users list */}
      <div className="border border-gray-800 rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-gray-800 bg-gray-900/50">
          <h2 className="text-sm font-medium text-gray-300">
            Users ({loading ? '...' : users.length})
          </h2>
        </div>
        {loading ? (
          <div className="p-5 text-gray-600 text-sm">Loading...</div>
        ) : users.length === 0 ? (
          <div className="p-5 text-gray-600 text-sm">No users yet.</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-gray-600 border-b border-gray-800">
                <th className="text-left px-5 py-2">Username</th>
                <th className="text-left px-5 py-2">Email</th>
                <th className="text-left px-5 py-2">Role</th>
                <th className="text-left px-5 py-2">Created</th>
                <th className="text-left px-5 py-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-gray-800/50 hover:bg-gray-900/30">
                  <td className="px-5 py-3 text-gray-200 font-medium">
                    {u.username}
                    <span className="text-xs text-gray-700 font-mono ml-2">{u.id.slice(0, 8)}</span>
                  </td>
                  <td className="px-5 py-3 text-gray-500">{u.email || '—'}</td>
                  <td className="px-5 py-3">
                    {u.is_admin ? (
                      <span className="text-xs text-purple-400 bg-purple-900/30 border border-purple-800/50 px-2 py-0.5 rounded">admin</span>
                    ) : (
                      <span className="text-xs text-gray-600">user</span>
                    )}
                  </td>
                  <td className="px-5 py-3 text-gray-600 text-xs">{u.created_at.slice(0, 10)}</td>
                  <td className="px-5 py-3">
                    <button
                      onClick={() => setSelectedUser(u)}
                      className="text-xs text-indigo-400 hover:text-indigo-300 mr-3"
                    >
                      API Keys
                    </button>
                    <button
                      onClick={() => handleDeleteUser(u.id, u.username)}
                      className="text-xs text-red-500 hover:text-red-400"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
