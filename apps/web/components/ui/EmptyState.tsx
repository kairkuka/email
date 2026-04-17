type Props = {
  message?: string;
  icon?: string;
};

export function EmptyState({ message = "No items found.", icon = "—" }: Props) {
  return (
    <div className="rounded-lg border border-dashed border-gray-300 bg-white p-10 text-center">
      <p className="text-2xl text-gray-400">{icon}</p>
      <p className="mt-2 text-sm text-gray-500">{message}</p>
    </div>
  );
}
