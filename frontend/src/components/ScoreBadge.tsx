interface Props {
  score: number | null | undefined;
  size?: "sm" | "md";
}

export default function ScoreBadge({ score, size = "sm" }: Props) {
  if (score === null || score === undefined) {
    return <span className="text-slate-400">—</span>;
  }

  const color =
    score <= 40
      ? "bg-red-100 text-red-700 ring-red-200"
      : score <= 70
        ? "bg-yellow-100 text-yellow-800 ring-yellow-200"
        : "bg-green-100 text-green-700 ring-green-200";

  const sizeClasses = size === "md" ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-xs";

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full font-semibold ring-1 ring-inset ${color} ${sizeClasses}`}
    >
      {score}/100
    </span>
  );
}
