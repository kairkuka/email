"use client";

import { useEffect, useState } from "react";
import { Nav } from "@/components/Nav";
import { PageHeader } from "@/components/ui/PageHeader";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { EmptyState } from "@/components/ui/EmptyState";
import { listReplies } from "@/lib/api/replies";
import type { ReplyRead } from "@/lib/api/types";

export default function RepliesPage() {
  const [replies, setReplies] = useState<ReplyRead[]>([]);
  const [total, setTotal] = useState(0);
  const [classificationFilter, setClassificationFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<string | null>(null);

  async function load() {
    setLoading(true); setError(null);
    try {
      const params = classificationFilter ? { classification: classificationFilter } : undefined;
      const page = await listReplies(params);
      setReplies(page.items);
      setTotal(page.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load replies");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [classificationFilter]);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <PageHeader title="Replies" subtitle={`${total} total`} />

        <div className="mb-4 flex items-center gap-3">
          <label className="text-sm text-gray-600">Classification:</label>
          <select
            value={classificationFilter}
            onChange={(e) => setClassificationFilter(e.target.value)}
            className="rounded border border-gray-300 px-3 py-1.5 text-sm"
          >
            <option value="">All</option>
            <option value="interested">Interested</option>
            <option value="not_interested">Not Interested</option>
            <option value="question">Question</option>
            <option value="out_of_office">Out of Office</option>
            <option value="other">Other</option>
          </select>
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : replies.length === 0 ? (
          <EmptyState message="No replies found." icon="✉" />
        ) : (
          <div className="divide-y divide-gray-100 overflow-hidden rounded-lg border border-gray-200 bg-white">
            {replies.map((reply) => (
              <div key={reply.id} className="p-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <p className="truncate font-medium text-gray-900">{reply.subject ?? "(no subject)"}</p>
                      {reply.classification && <Badge value={reply.classification} label={reply.classification} />}
                      {!reply.classification && (
                        <span className="rounded-full bg-yellow-100 px-2 py-0.5 text-xs font-medium text-yellow-700">
                          Unclassified
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 text-xs text-gray-500">
                      {reply.from_name ?? reply.from_email ?? "Unknown sender"}
                      {reply.sent_at && ` · ${new Date(reply.sent_at).toLocaleDateString()}`}
                    </p>
                  </div>
                  <button
                    onClick={() => setExpanded(expanded === reply.id ? null : reply.id)}
                    className="shrink-0 text-xs text-gray-400 hover:text-gray-700"
                  >
                    {expanded === reply.id ? "Collapse" : "Expand"}
                  </button>
                </div>

                {expanded === reply.id && (
                  <div className="mt-3">
                    <div className="rounded-lg border border-gray-100 bg-gray-50 p-3">
                      <pre className="whitespace-pre-wrap text-sm text-gray-800">{reply.body_snapshot ?? "—"}</pre>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
