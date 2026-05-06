interface Props {
  icon: string;
  title: string;
  value: string | number;
  subtitle?: string;
  accent?: "indigo" | "green" | "red" | "amber";
}

const accentMap = {
  indigo: "bg-indigo-50 text-indigo-600",
  green: "bg-green-50 text-green-600",
  red: "bg-red-50 text-red-600",
  amber: "bg-amber-50 text-amber-600",
};

export default function StatCard({
  icon,
  title,
  value,
  subtitle,
  accent = "indigo",
}: Props) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <p className="mt-2 text-3xl font-bold text-slate-900 tabular-nums">{value}</p>
          {subtitle && (
            <p className="mt-1 text-xs text-slate-400">{subtitle}</p>
          )}
        </div>
        <div
          className={`flex h-10 w-10 items-center justify-center rounded-lg text-lg ${accentMap[accent]}`}
        >
          {icon}
        </div>
      </div>
    </div>
  );
}
