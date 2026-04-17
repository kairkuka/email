"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Nav } from "@/components/Nav";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { EmptyState } from "@/components/ui/EmptyState";
import { listLeads, scoreLead, generateDraft, previewDraft } from "@/lib/api/leads";
import type { LeadRead, PreviewDraftResponse } from "@/lib/api/types";

const STATUSES = ["", "new", "sourced", "contacted", "replied", "meeting", "rejected", "closed"];

function DraftPreviewModal({ preview, onClose }: { preview: PreviewDraftResponse; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="w-full max-w-2xl rounded-xl bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Draft Preview</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-700">✕</button>
        </div>
        <div className="mt-4 rounded-lg border border-gray-200 bg-gray-50 p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">Subject</p>
          <p className="mt-1 text-sm font-medium text-gray-900">{preview.subject}</p>
        </div>
        <div className="mt-3 rounded-lg border border-gray-200 bg-gray-50 p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">Body</p>
          <pre className="mt-1 whitespace-pre-wrap text-sm text-gray-800">{preview.body}</pre>
        </div>
        <div className="mt-4 flex justify-end">
          <button
            onClick={onClose}
            className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

function LeadRow({ lead, onAction }: { lead: LeadRead; onAction: () => void }) {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<PreviewDraftResponse | null>(null);

  async function doScore() {
    setBusy("score"); setError(null);
    try { await scoreLead(lead.id); onAction(); }
    catch (e) { setError(e instanceof Error ? e.message : "Error"); }
    finally { setBusy(null); }
  }

  async function doPreview() {
    setBusy("preview"); setError(null);
    try { const p = await previewDraft(lead.id); setPreview(p); }
    catch (e) { setError(e instanceof Error ? e.message : "Error"); }
    finally { setBusy(null); }
  }

  async function doGenerate() {
    setBusy("generate"); setError(null);
    try { await generateDraft(lead.id); onAction(); }
    catch (e) { setError(e instanceof Error ? e.message : "Error"); }
    finally { setBusy(null); }
  }

  return (
    <>
      <tr className="hover:bg-gray-50">
        <td className="px-4 py-3">
          <Link href={`/leads/${lead.id}`} className="font-medium text-gray-900 hover:text-blue-600">
            {lead.investor?.person_name ?? lead.investor?.investor_name ?? lead.id}
          </Link>
          {error && <p className="mt-0.5 text-xs text-red-600">{error}</p>}
        </td>
        <td className="px-4 py-3 text-gray-600">{lead.campaign?.name ?? "—"}</td>
        <td className="px-4 py-3"><Badge value={lead.status} /></td>
        <td className="px-4 py-3 text-gray-600">—</td>
        <td className="px-4 py-3">
          <div className="flex gap-2">
            <button
              onClick={doScore}
              disabled={!!busy}
              className="rounded px-2 py-1 text-xs text-gray-600 ring-1 ring-gray-300 hover:bg-gray-100 disabled:opacity-40"
            >
              {busy === "score" ? "…" : "Score"}
            </button>
            <button
              onClick={doPreview}
              disabled={!!busy}
              className="rounded px-2 py-1 text-xs text-gray-600 ring-1 ring-gray-300 hover:bg-gray-100 disabled:opacity-40"
            >
              {busy === "preview" ? "…" : "Preview Draft"}
            </button>
            <button
              onClick={doGenerate}
              disabled={!!busy}
              className="rounded px-2 py-1 text-xs text-gray-600 ring-1 ring-gray-300 hover:bg-gray-100 disabled:opacity-40"
            >
              {busy === "generate" ? "…" : "Generate Draft"}
            </button>
          </div>
        </td>
      </tr>
      {preview && <DraftPreviewModal preview={preview} onClose={() => setPreview(null)} />}
    </>
  );
}

export default function LeadsPage() {
  const [leads, setLeads] = useState<LeadRead[]>([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const page = await listLeads(status ? { status } : undefined);
      setLeads(page.items);
      setTotal(page.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load leads");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [status]);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-6xl px-6 py-8">
        <PageHeader title="Leads" subtitle={`${total} total`} />

        <div className="mb-4 flex items-center gap-3">
          <label className="text-sm text-gray-600">Status:</label>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="rounded border border-gray-300 px-3 py-1.5 text-sm"
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s || "All"}</option>
            ))}
          </select>
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : leads.length === 0 ? (
          <EmptyState message="No leads found." />
        ) : (
          <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
            <table className="w-full text-sm">
              <thead className="border-b border-gray-100 bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Investor</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Campaign</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Status</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Drafts</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {leads.map((lead) => (
                  <LeadRow key={lead.id} lead={lead} onAction={load} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
