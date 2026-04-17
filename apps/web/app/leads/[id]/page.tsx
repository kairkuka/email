"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Nav } from "@/components/Nav";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { getLeadDetail } from "@/lib/api/leads";
import type { LeadDetailRead } from "@/lib/api/types";

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">{label}</p>
      <p className="mt-0.5 text-sm text-gray-900">{value ?? "—"}</p>
    </div>
  );
}

export default function LeadDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [lead, setLead] = useState<LeadDetailRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await getLeadDetail(id);
      setLead(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load lead");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [id]);

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-4xl px-6 py-8">
        <div className="mb-6">
          <Link href="/leads" className="text-sm text-gray-500 hover:text-gray-900">← Leads</Link>
        </div>

        {error && <ErrorBanner message={error} onRetry={load} />}

        {loading ? (
          <div className="mt-12 flex justify-center"><Spinner size="lg" /></div>
        ) : lead ? (
          <>
            <div className="flex items-start justify-between">
              <div>
                <h1 className="text-2xl font-bold text-gray-900">
                  {lead.investor?.person_name ?? lead.investor?.investor_name ?? lead.id}
                </h1>
                {lead.investor?.investor_name && lead.investor?.person_name && (
                  <p className="mt-0.5 text-sm text-gray-500">{lead.investor.investor_name}</p>
                )}
              </div>
              <Badge value={lead.status} />
            </div>

            <div className="mt-6 grid grid-cols-2 gap-6 rounded-lg border border-gray-200 bg-white p-6 sm:grid-cols-3">
              <Field label="Campaign" value={lead.campaign?.name} />
              <Field label="Region" value={lead.region_key} />
              <Field label="Draft Count" value={lead.draft_count} />
              <Field label="Outbound" value={lead.outbound_count} />
              <Field label="Inbound" value={lead.inbound_count} />
              {lead.latest_next_action && (
                <div className="col-span-2 sm:col-span-3">
                  <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">Next Action</p>
                  <div className="mt-1 rounded-lg border border-gray-100 bg-gray-50 p-3">
                    <p className="text-sm font-medium text-gray-900">{lead.latest_next_action.action_type}</p>
                    <p className="mt-0.5 text-xs text-gray-500">{lead.latest_next_action.reason}</p>
                    {lead.latest_next_action.suggested_status && (
                      <p className="mt-1 text-xs text-gray-500">
                        Suggested status: <Badge value={lead.latest_next_action.suggested_status} />
                      </p>
                    )}
                  </div>
                </div>
              )}
            </div>
          </>
        ) : null}
      </main>
    </div>
  );
}
