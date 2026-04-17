const VARIANTS: Record<string, string> = {
  // Lead / sequence statuses
  new: "bg-gray-100 text-gray-700",
  sourced: "bg-blue-100 text-blue-700",
  contacted: "bg-yellow-100 text-yellow-700",
  replied: "bg-green-100 text-green-700",
  meeting: "bg-purple-100 text-purple-700",
  rejected: "bg-red-100 text-red-700",
  closed: "bg-gray-200 text-gray-600",
  // Approval
  pending: "bg-yellow-100 text-yellow-700",
  approved: "bg-green-100 text-green-700",
  sent: "bg-blue-100 text-blue-700",
  // Discovery review
  shortlisted: "bg-indigo-100 text-indigo-700",
  promoted: "bg-green-200 text-green-800",
  // Sequence
  active: "bg-green-100 text-green-700",
  paused: "bg-yellow-100 text-yellow-700",
  completed: "bg-gray-200 text-gray-600",
  stopped: "bg-red-100 text-red-700",
  // Campaign status
  draft: "bg-gray-100 text-gray-700",
  // Search status
  running: "bg-blue-100 text-blue-700",
  // fallback
  _default: "bg-gray-100 text-gray-600",
};

type Props = { value: string; label?: string };

export function Badge({ value, label }: Props) {
  const cls = VARIANTS[value] ?? VARIANTS._default;
  return (
    <span
      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}
    >
      {label ?? value}
    </span>
  );
}
