export function Spinner({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
  const cls =
    size === "sm"
      ? "h-4 w-4 border-2"
      : size === "lg"
        ? "h-10 w-10 border-2"
        : "h-8 w-8 border-2";
  return (
    <div
      className={`${cls} animate-spin rounded-full border-gray-300 border-t-gray-600`}
      role="status"
      aria-label="Loading"
    />
  );
}
