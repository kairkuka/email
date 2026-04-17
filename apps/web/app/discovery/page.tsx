"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Nav } from "@/components/Nav";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { EmptyState } from "@/components/ui/EmptyState";
import {
  listDiscoverySources,
  listDiscoverySearches,
  createDiscoverySearch,
  runDiscoverySearch,
} from "@/lib/api/discovery";
import type { DiscoverySearchRead, DiscoverySourceInfo } from "@/lib/api/types";

function CreateSearchForm({ sources, onCreated }: { sources: DiscoverySourceInfo[]; onCreated: () => void }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [source, setSource] = useState(sources[0]?.source_type ?? "linkedin");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true); setError(null);
    try {
      await createDiscoverySearch({ query_name: query, source_type: source });
      setQuery(""); setOpen(false); onCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create search");
    } finally {
      setSaving(false);
    }
  }

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700"
      >
        New Search
      </button>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <form onSubmit={handleSubmit} className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
        <h2 className="mb-4 text-lg font-semibold text-gray-900">New Discovery Search</h2>
        {error && <ErrorBanner message={error} />}
        <div className="mt-3 space-y-3">
          <div>
            <label className="block text-xs font-medium text-gray-700">Query</label>
            <input
              required
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="mt-1 w-full rounded border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-400"
              placeholder="e.g. fintech seed investors US"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-700">Source</label>
            <select
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="mt-1 w-full rounded border border-gray-300 px-3 py-2 text-sm"
            >
              {sources.map((s) => <option key={s.source_type} value={s.source_type}>{s.display_name}</option>)}
            </select>
          </div>
        </div>
        <div className="mt-5 flex justify-end gap-2">
          <button type="button" onClick={() => setOpen(false)} className="rounded px-4 py-2 text-sm text-gray-600 hover:text-gray-900">
            Cancel
          </button>
          <button
            type="submit"
            disabled={saving}
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:opacity-50"
          >
            {saving ? "Creating…" : "Create"}
          </button>
        </div>
      </form>
    </div>
  );
}

function SearchRow({ search, onRun }: { search: DiscoverySearchRead; onRun: () => void }) {
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function doRun() {
    setRunning(true); setError(null);
    try { await runDiscoverySearch(search.id); onRun(); }
    catch (e) { setError(e instanceof Error ? e.message : "Error"); }
    finally { setRunning(false); }
  }

  return (
    <tr className="hover:bg-gray-50">
      <td className="px-4 py-3">
        <Link href={`/discovery/${search.id}`} className="font-medium text-gray-900 hover:text-blue-600">
          {search.query_name}
        </Link>
        {error && <p className="mt-0.5 text-xs text-red-600">{error}</p>}
      </td>
      <td className="px-4 py-3 text-gray-600">{search.source_type}</td>
      <td className="px-4 py-3"><Badge value={search.status} /></td>
      <td className="px-4 py-3 text-gray-600">{search.result_count ?? 0}</td>
      <td className="px-4 py-3">
        <div className="flex gap-2">
          <button
            onClick={doRun}
            disabled={running || search.status === "running"}
            className="rounded px-2 py-1 text-xs text-gray-600 ring-1 ring-gray-300 hover:bg-gray-100 disabled:opacity-40"
          >
            {running ? "…" : "Run"}
          </button>
          <Link
            href={`/discovery/${search.id}`}
            className="rounded px-2 py-1 text-xs text-gray-600 ring-1 ring-gray-300 hover:bg-gray-100"
          >
            Results
          </Link>
        </div>
      </td>
    </tr>
  );
}

export default function DiscoveryPage() {
  const [searches, setSearches] = useState<DiscoverySearchRead[]>([]);
  const [sources, setSources] = useState<DiscoverySourceInfo[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true); setError(null);
    try {
      const [page, srcs] = await Promise.all([listDiscoverySearches(), listDiscoverySources()]);
      setSearches(page.items);
      setTotal(page.total);
      setSources(srcs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load discovery");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <PageHeader
          title="Discovery"
          subtitle={`${total} searches`}
          action={<CreateSearchForm sources={sources} onCreated={load} />}
        />

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : searches.length === 0 ? (
          <EmptyState message="No discovery searches yet." />
        ) : (
          <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
            <table className="w-full text-sm">
              <thead className="border-b border-gray-100 bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Query</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Source</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Status</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Results</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {searches.map((s) => (
                  <SearchRow key={s.id} search={s} onRun={load} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
