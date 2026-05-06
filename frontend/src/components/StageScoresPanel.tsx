import type { StageScores } from "../types";

interface Props {
  scores: StageScores;
}

interface Stage {
  key: keyof StageScores;
  label: string;
  hint: string;
  icon: string;
}

const STAGES: Stage[] = [
  {
    key: "greeting",
    label: "Salomlashish",
    hint: "ism, kompaniya, qo'ng'iroq sababi",
    icon: "👋",
  },
  {
    key: "needs_discovery",
    label: "Ehtiyoj aniqlash",
    hint: "kamida 3 ta savol",
    icon: "🔍",
  },
  {
    key: "presentation",
    label: "Taqdim etish",
    hint: "foyda + narx + kafolat",
    icon: "📦",
  },
  {
    key: "objection_handling",
    label: "E'tiroz ishlash",
    hint: "eshit → tushun → javob ber",
    icon: "💬",
  },
  {
    key: "closing",
    label: "Yopish",
    hint: "konkret sana kelishish",
    icon: "🤝",
  },
];

function colorFor(score: number): { bar: string; text: string } {
  // 0-20 oralig'i: 0-8 qizil, 9-14 sariq, 15-20 yashil
  if (score <= 8) return { bar: "bg-red-500", text: "text-red-700" };
  if (score <= 14) return { bar: "bg-yellow-500", text: "text-yellow-700" };
  return { bar: "bg-green-500", text: "text-green-700" };
}

export default function StageScoresPanel({ scores }: Props) {
  const total =
    scores.greeting +
    scores.needs_discovery +
    scores.presentation +
    scores.objection_handling +
    scores.closing;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-base font-semibold text-slate-900">
            Sotuv skripti bosqichlari
          </h3>
          <p className="text-xs text-slate-500">
            Har bir bosqich 0-20 ball — yig'indisi umumiy ballga teng
          </p>
        </div>
        <div className="text-right">
          <p className="text-2xl font-bold tabular-nums text-slate-900">
            {total}
            <span className="text-sm font-normal text-slate-400">/100</span>
          </p>
        </div>
      </div>

      <div className="space-y-3">
        {STAGES.map((stage, idx) => {
          const value = scores[stage.key];
          const pct = (value / 20) * 100;
          const c = colorFor(value);

          return (
            <div key={stage.key}>
              <div className="mb-1 flex items-center justify-between text-sm">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono text-slate-400">
                    {idx + 1}.
                  </span>
                  <span className="text-base">{stage.icon}</span>
                  <span className="font-medium text-slate-800">{stage.label}</span>
                  <span className="hidden text-xs text-slate-400 sm:inline">
                    · {stage.hint}
                  </span>
                </div>
                <span className={`font-semibold tabular-nums ${c.text}`}>
                  {value}
                  <span className="text-xs font-normal text-slate-400">/20</span>
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full rounded-full transition-all duration-700 ${c.bar}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
