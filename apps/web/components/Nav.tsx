"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { label: "Dashboard", href: "/" },
  { label: "Campaigns", href: "/campaigns" },
  { label: "Leads", href: "/leads" },
  { label: "Discovery", href: "/discovery" },
  { label: "Drafts", href: "/drafts" },
  { label: "Replies", href: "/replies" },
  { label: "Sequences", href: "/sequences" },
];

export function Nav() {
  const pathname = usePathname();

  return (
    <nav
      className="flex items-center gap-6 border-b border-gray-200 bg-white px-6 py-3"
      data-testid="main-nav"
    >
      <Link
        href="/"
        className="text-base font-bold tracking-tight text-gray-900 hover:text-gray-700"
      >
        Outreach CRM
      </Link>
      <div className="flex gap-1">
        {LINKS.map((l) => {
          const active =
            l.href === "/" ? pathname === "/" : pathname.startsWith(l.href);
          return (
            <Link
              key={l.href}
              href={l.href}
              className={`rounded px-3 py-1.5 text-sm transition-colors ${
                active
                  ? "bg-gray-100 font-medium text-gray-900"
                  : "text-gray-500 hover:text-gray-900"
              }`}
            >
              {l.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
