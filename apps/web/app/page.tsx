"use client";

import { useEffect, useState } from "react";
import { Nav } from "@/components/Nav";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { listCampaigns } from "@/lib/api/campaigns";
import { listLeads } from "@/lib/api/leads";
import { listDrafts } from "@/lib/api/drafts";
import { listReplies } from "@/lib/api/replies";
import { listEnrollments } from "@/lib/api/sequences";
import { listDiscoverySearches } from "@/lib/api/discovery";
import type { DiscoverySearchRead } from "@/lib/api/types";

type Summary = {
  campaigns: number;
  leads: number;
  pendingDrafts: number;
  unclassifiedReplies: number;
  activeEnrollments: number;
  recentSearches: DiscoverySearchRead[];
};

function StatCard({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-5">
      <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">{label}</p>
      <p className="mt-1 text-3xl font-bold text-gray-900">{value}</p>
    </div>
  );
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const [campaigns, leads, drafts, replies, enrollments, searches] = await Promise.all([
        listCampaigns(),
        listLeads(),
        listDrafts({ approval_status: "pending" }),
        listReplies(),
        listEnrollments({ status: "active" }),
        listDiscoverySearches(),
      ]);
      setSummary({
        campaigns: campaigns.total,
        leads: leads.total,
        pendingDrafts: drafts.total,
        unclassifiedReplies: replies.total,
        activeEnrollments: enrollments.total,
        recentSearches: searches.items.slice(0, 5),
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">Investor Outreach CRM — overview</p>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} onRetry={load} />
          </div>
        )}

        {loading ? (
          <div className="mt-12 flex justify-center">
            <Spinner size="lg" />
          </div>
        ) : summary ? (
          <>
            <section className="mt-8">
              <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">
                Summary
              </h2>
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
                <StatCard label="Campaigns" value={summary.campaigns} />
                <StatCard label="Leads" value={summary.leads} />
                <StatCard label="Pending Drafts" value={summary.pendingDrafts} />
                <StatCard label="Unread Replies" value={summary.unclassifiedReplies} />
                <StatCard label="Active Sequences" value={summary.activeEnrollments} />
              </div>
            </section>

            <section className="mt-10">
              <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">
                Recent Discovery Searches
              </h2>
              {summary.recentSearches.length === 0 ? (
                <div className="rounded-lg border border-dashed border-gray-300 bg-white p-8 text-center text-sm text-gray-400">
                  No discovery searches yet.
                </div>
              ) : (
                <div className="divide-y divide-gray-100 rounded-lg border border-gray-200 bg-white">
                  {summary.recentSearches.map((s) => (
                    <div key={s.id} className="flex items-center justify-between px-4 py-3">
                      <div>
                        <p className="text-sm font-medium text-gray-900">{s.query_name}</p>
                        <p className="text-xs text-gray-500">{s.source_type}</p>
                      </div>
                      <span className="text-xs text-gray-400">{s.status}</span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </>
        ) : null}
      </main>
    </div>
  );
}
