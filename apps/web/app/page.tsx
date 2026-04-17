import { Nav } from "@/components/Nav";
import { StatusCard } from "@/components/StatusCard";
import { fetchHealth } from "@/lib/api";

export default async function DashboardPage() {
  const health = await fetchHealth();

  const variant = health?.status === "ok" ? "ok" : health === null ? "error" : "unknown";

  return (
    <div className="min-h-screen bg-gray-50 font-sans">
      <Nav />
      <main className="mx-auto max-w-5xl px-6 py-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">Investor Outreach CRM — admin shell</p>

        {/* System Status */}
        <section className="mt-8">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">
            System Status
          </h2>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatusCard
              title="API"
              value={health?.status ?? "unreachable"}
              variant={variant}
            />
            <StatusCard title="Environment" value={health?.env ?? "—"} variant="unknown" />
            <StatusCard title="Database" value="pending" variant="unknown" />
            <StatusCard title="Outlook" value="not configured" variant="unknown" />
          </div>
        </section>

        {/* Placeholder sections */}
        <section className="mt-10">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">
            Campaigns
          </h2>
          <div className="rounded-lg border border-dashed border-gray-300 bg-white p-8 text-center text-sm text-gray-400">
            No campaigns yet — coming in a future phase.
          </div>
        </section>

        <section className="mt-6">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">
            Leads
          </h2>
          <div className="rounded-lg border border-dashed border-gray-300 bg-white p-8 text-center text-sm text-gray-400">
            No leads yet — coming in a future phase.
          </div>
        </section>

        <section className="mt-6">
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-gray-400">
            Approval Queue
          </h2>
          <div className="rounded-lg border border-dashed border-gray-300 bg-white p-8 text-center text-sm text-gray-400">
            No items pending approval.
          </div>
        </section>
      </main>
    </div>
  );
}
