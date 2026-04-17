"use client";

import { useEffect, useState } from "react";
import { Nav } from "@/components/Nav";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { EmptyState } from "@/components/ui/EmptyState";
import { listSequences, listEnrollments } from "@/lib/api/sequences";
import type { SequenceTemplateRead, LeadSequenceStateRead } from "@/lib/api/types";

export default function SequencesPage() {
  const [templates, setTemplates] = useState<SequenceTemplateRead[]>([]);
  const [enrollments, setEnrollments] = useState<LeadSequenceStateRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<"templates" | "enrollments">("templates");
  const [enrollStatus, setEnrollStatus] = useState("active");

  async function load() {
    setLoading(true); setError(null);
    try {
      const [tmpl, enrl] = await Promise.all([
        listSequences(),
        listEnrollments(enrollStatus ? { status: enrollStatus } : undefined),
      ]);
      setTemplates(tmpl.items);
      setEnrollments(enrl.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load sequences");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [enrollStatus]);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <PageHeader title="Sequences" />

        <div className="mb-6 flex gap-1 border-b border-gray-200">
          {(["templates", "enrollments"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors ${
                tab === t
                  ? "border-b-2 border-gray-900 text-gray-900"
                  : "text-gray-500 hover:text-gray-900"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : tab === "templates" ? (
          templates.length === 0 ? (
            <EmptyState message="No sequence templates yet." />
          ) : (
            <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
              <table className="w-full text-sm">
                <thead className="border-b border-gray-100 bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Name</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Description</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Status</th>
                    <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {templates.map((t) => (
                    <tr key={t.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3 font-medium text-gray-900">{t.name}</td>
                      <td className="px-4 py-3 text-gray-500 text-xs">{t.description ?? "—"}</td>
                      <td className="px-4 py-3"><Badge value={t.is_active ? "active" : "inactive"} label={t.is_active ? "active" : "inactive"} /></td>
                      <td className="px-4 py-3 text-xs text-gray-500">{new Date(t.created_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : (
          <>
            <div className="mb-4 flex items-center gap-3">
              <label className="text-sm text-gray-600">Status:</label>
              <select
                value={enrollStatus}
                onChange={(e) => setEnrollStatus(e.target.value)}
                className="rounded border border-gray-300 px-3 py-1.5 text-sm"
              >
                <option value="">All</option>
                <option value="active">Active</option>
                <option value="paused">Paused</option>
                <option value="completed">Completed</option>
                <option value="stopped">Stopped</option>
              </select>
            </div>
            {enrollments.length === 0 ? (
              <EmptyState message="No enrollments found." />
            ) : (
              <div className="overflow-hidden rounded-lg border border-gray-200 bg-white">
                <table className="w-full text-sm">
                  <thead className="border-b border-gray-100 bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Lead</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Sequence</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Status</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Step</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">Next Send</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {enrollments.map((e) => (
                      <tr key={e.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-gray-900">{e.lead_id}</td>
                        <td className="px-4 py-3 text-gray-600">{e.template_id}</td>
                        <td className="px-4 py-3"><Badge value={e.status} /></td>
                        <td className="px-4 py-3 text-gray-600">{e.current_step_order ?? 0}</td>
                        <td className="px-4 py-3 text-gray-500 text-xs">
                          {e.next_run_at ? new Date(e.next_run_at).toLocaleString() : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
