const links = [
  { label: "Dashboard", href: "/" },
  { label: "Campaigns", href: "/campaigns" },
  { label: "Leads", href: "/leads" },
  { label: "Approval Queue", href: "/approvals" },
];

export function Nav() {
  return (
    <nav className="flex items-center gap-6 border-b border-gray-200 bg-white px-6 py-3">
      <span className="text-base font-bold tracking-tight text-gray-900">Outreach CRM</span>
      <div className="flex gap-4">
        {links.map((l) => (
          <a
            key={l.href}
            href={l.href}
            className="text-sm text-gray-500 hover:text-gray-900 transition-colors"
          >
            {l.label}
          </a>
        ))}
      </div>
    </nav>
  );
}
