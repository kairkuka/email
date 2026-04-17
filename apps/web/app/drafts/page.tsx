"use client";

import { useEffect, useState } from "react";
import { Nav } from "@/components/Nav";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { EmptyState } from "@/components/ui/EmptyState";
import { listDrafts, sendDraft } from "@/lib/api/drafts";
import type { DraftRead } from "@/lib/api/types";

function DraftRow({ draft, onAction }: { draft: DraftRead; onAction: () => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function doSend() {
    setBusy(true); setError(null);
    try { await sendDraft(draft.id); onAction(); }
    catch (e) { setError(e instanceof Error ? e.message : "Error"); }
    finally { setBusy(false); }
  }

  return (
    <tr className="hover:bg-gray-50">
      <td className="px-4 py-3">
        <p className="font-medium text-gray-900">{draft.subject}</p>
        <p className="mt-0.5 text-xs text-gray-500 line-clamp-1">{draft.body?.slice(0, 120)}</p>
        {error && <p className="mt-0.5 text-xs text-red-600">{error}</p>}
      </td>
      <td className="px-4 py-3 text-gray-600">{draft.lead_id}</td>
      <td className="px-4 py-3"><Badge value={draft.approval_status} /></td>
      <td className="px-4 py-3 text-gray-500 text-xs">{draft.created_at ? new Date(draft.created_at).toLocaleDateString() : "—"}</td>
      <td className="px-4 py-3">
        {draft.approval_status === "pending" && (
          <button
            onClick={doSend}
            disabled={busy}
            className="rounded px-2 py-1 text-xs text-blue-600 ring-1 ring-blue-200 hover:bg-blue-50 disabled:opacity-40"
          >
            {busy ? "Sending…" : "Send"}
          </button>
        )}
      </td>
    </tr>
  );
}

export default function DraftsPage() {
  const [drafts, setDrafts] = useState<DraftRead[]>([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("pending");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true); setError(null);
    try {
      const page = await listDrafts(status ? { approval_status: status } : undefined);
      setDrafts(page.items);
      setTotal(page.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load drafts");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [status]);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <PageHeader title="Drafts" subtitle={`${total} ${status || "total"}`} />

        <div className="mb-4 flex items-center gap-3">
          <label className="text-sm text-gray-600">Status:</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="rounded border border-gray-300 px-3 py-1.5 text-sm"
          >
            <option value="">All</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="sent">Sent</option>
          </select>
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : drafts.length === 0 ? (
          <EmptyState message="No drafts found." />
        ) : (
          <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
            <table className="w-full text-sm">
              <thead className="border-b border-gray-100 bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Subject / Preview</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Lead</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Status</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Created</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {drafts.map((d) => (
                  <DraftRow key={d.id} draft={d} onAction={load} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
