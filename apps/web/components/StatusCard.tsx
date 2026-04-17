type Props = {
  title: string;
  value: string;
  variant?: "ok" | "error" | "unknown";
};

export function StatusCard({ title, value, variant = "unknown" }: Props) {
  const dot: Record<string, string> = {
    ok: "bg-green-500",
    error: "bg-red-500",
    unknown: "bg-gray-400",
  };

  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{title}</p>
      <div className="mt-2 flex items-center gap-2">
        <span className={`h-2 w-2 rounded-full ${dot[variant]}`} />
        <span className="text-sm font-semibold text-gray-800">{value}</span>
      </div>
    </div>
  );
}
