import type { Issue } from "../types";

interface Props {
  issue: Issue;
}

const levelStyles: Record<
  Issue["level"],
  { border: string; badge: string; label: string; icon: string }
> = {
  critical: {
    border: "border-l-red-500",
    badge: "bg-red-100 text-red-700",
    label: "Jiddiy",
    icon: "🚨",
  },
  warning: {
    border: "border-l-yellow-500",
    badge: "bg-yellow-100 text-yellow-800",
    label: "Ogohlantirish",
    icon: "⚠️",
  },
  tip: {
    border: "border-l-green-500",
    badge: "bg-green-100 text-green-700",
    label: "Tavsiya",
    icon: "💡",
  },
};

export default function IssueCard({ issue }: Props) {
  const style = levelStyles[issue.level];

  return (
    <div
      className={`rounded-lg border border-slate-200 border-l-4 bg-white p-4 shadow-sm ${style.border}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="text-lg">{style.icon}</span>
          <h4 className="font-semibold text-slate-900">{issue.category}</h4>
        </div>
        <span
          className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${style.badge}`}
        >
          {style.label}
        </span>
      </div>

      <p className="mt-3 text-sm text-slate-700">{issue.description}</p>

      <div className="mt-3 rounded-md bg-slate-50 p-3 text-sm text-slate-600">
        <span className="font-medium text-slate-700">Tavsiya: </span>
        {issue.recommendation}
      </div>
    </div>
  );
}
