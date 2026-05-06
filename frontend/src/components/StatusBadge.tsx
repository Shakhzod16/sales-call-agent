interface Props {
  status: string;
}

const statusMap: Record<string, { color: string; label: string }> = {
  done: { color: "bg-green-100 text-green-700 ring-green-200", label: "Tayyor" },
  pending: { color: "bg-slate-100 text-slate-700 ring-slate-200", label: "Kutilmoqda" },
  error: { color: "bg-red-100 text-red-700 ring-red-200", label: "Xato" },
};

export default function StatusBadge({ status }: Props) {
  const cfg = statusMap[status] ?? {
    color: "bg-slate-100 text-slate-700 ring-slate-200",
    label: status,
  };

  return (
    <span
      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${cfg.color}`}
    >
      {cfg.label}
    </span>
  );
}
