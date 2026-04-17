"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Nav } from "@/components/Nav";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { EmptyState } from "@/components/ui/EmptyState";
import { listDiscoveryResults, updateDiscoveryResult, promoteDiscoveryResult } from "@/lib/api/discovery";
import type { DiscoveryResultRead } from "@/lib/api/types";

function ResultRow({ result, onAction }: { result: DiscoveryResultRead; onAction: () => void }) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function doUpdate(review_status: string) {
    setBusy(review_status); setError(null);
    try {
      await updateDiscoveryResult(result.id, { review_status });
      onAction();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error");
    } finally {
      setBusy(null);
    }
  }

  async function doPromote() {
    setBusy("promote"); setError(null);
    try {
      await promoteDiscoveryResult(result.id);
      onAction();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error");
    } finally {
      setBusy(null);
    }
  }

  return (
    <tr className="hover:bg-gray-50">
      <td className="px-4 py-3">
        <p className="font-medium text-gray-900">{result.person_name ?? result.investor_name}</p>
        {result.investor_name && result.person_name && (
          <p className="text-xs text-gray-500">{result.investor_name}</p>
        )}
        {error && <p className="mt-0.5 text-xs text-red-600">{error}</p>}
      </td>
      <td className="px-4 py-3 text-gray-600">{result.role ?? "—"}</td>
      <td className="px-4 py-3"><Badge value={result.review_status} /></td>
      <td className="px-4 py-3">
        <div className="flex gap-2">
          {result.review_status !== "shortlisted" && (
            <button
              onClick={() => doUpdate("shortlisted")}
              disabled={!!busy}
              className="rounded px-2 py-1 text-xs text-indigo-600 ring-1 ring-indigo-200 hover:bg-indigo-50 disabled:opacity-40"
            >
              {busy === "shortlisted" ? "…" : "Shortlist"}
            </button>
          )}
          {result.review_status !== "rejected" && (
            <button
              onClick={() => doUpdate("rejected")}
              disabled={!!busy}
              className="rounded px-2 py-1 text-xs text-red-600 ring-1 ring-red-200 hover:bg-red-50 disabled:opacity-40"
            >
              {busy === "rejected" ? "…" : "Reject"}
            </button>
          )}
          {result.review_status === "shortlisted" && (
            <button
              onClick={doPromote}
              disabled={!!busy}
              className="rounded px-2 py-1 text-xs text-green-700 ring-1 ring-green-200 hover:bg-green-50 disabled:opacity-40"
            >
              {busy === "promote" ? "…" : "Promote to Lead"}
            </button>
          )}
        </div>
      </td>
    </tr>
  );
}

export default function DiscoveryResultsPage() {
  const { searchId } = useParams<{ searchId: string }>();
  const [results, setResults] = useState<DiscoveryResultRead[]>([]);
  const [total, setTotal] = useState(0);
  const [reviewStatus, setReviewStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true); setError(null);
    try {
      const page = await listDiscoveryResults(searchId, reviewStatus ? { review_status: reviewStatus } : undefined);
      setResults(page.items);
      setTotal(page.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load results");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [searchId, reviewStatus]);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <div className="mb-6">
          <Link href="/discovery" className="text-sm text-gray-500 hover:text-gray-900">← Discovery</Link>
        </div>

        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Search Results</h1>
            <p className="mt-0.5 text-sm text-gray-500">{total} results</p>
          </div>
          <div className="flex items-center gap-3">
            <label className="text-sm text-gray-600">Filter:</label>
            <select
              value={reviewStatus}
              onChange={(e) => setReviewStatus(e.target.value)}
              className="rounded border border-gray-300 px-3 py-1.5 text-sm"
            >
              <option value="">All</option>
              <option value="pending">Pending</option>
              <option value="shortlisted">Shortlisted</option>
              <option value="rejected">Rejected</option>
              <option value="promoted">Promoted</option>
            </select>
          </div>
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : results.length === 0 ? (
          <EmptyState message="No results found." />
        ) : (
          <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
            <table className="w-full text-sm">
              <thead className="border-b border-gray-100 bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Name</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Title</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Status</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {results.map((r) => (
                  <ResultRow key={r.id} result={r} onAction={load} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
