import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getAgents } from "../api/client";
import ScoreBadge from "../components/ScoreBadge";
import Spinner from "../components/Spinner";
import type { AgentStats } from "../types";
import { formatDate, formatNumber } from "../utils/format";

export default function Agents() {
  const [agents, setAgents] = useState<AgentStats[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    async function load() {
      try {
        const data = await getAgents();
        if (mounted) setAgents(data);
      } catch (e) {
        if (mounted) {
          setError(e instanceof Error ? e.message : "Ma'lumot olinmadi");
        }
      }
    }

    load();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Sotuvchilar</h1>
        <p className="text-sm text-slate-500">
          Barcha sotuvchilar bo'yicha umumiy statistika
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        {agents === null ? (
          <div className="p-6">
            <Spinner label="Sotuvchilar ro'yxati yuklanmoqda…" />
          </div>
        ) : agents.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Hali tahlil qilingan qo'ng'iroqlar yo'q.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3 font-medium">#</th>
                  <th className="px-5 py-3 font-medium">Agent ID</th>
                  <th className="px-5 py-3 font-medium">Jami qo'ng'iroqlar</th>
                  <th className="px-5 py-3 font-medium">O'rtacha ball</th>
                  <th className="px-5 py-3 font-medium">Jiddiy xatolar (o'rt.)</th>
                  <th className="px-5 py-3 font-medium">Oxirgi qo'ng'iroq</th>
                  <th className="px-5 py-3 font-medium text-right">Amal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {agents.map((a, idx) => (
                  <tr key={a.agent_id} className="hover:bg-slate-50">
                    <td className="px-5 py-3 text-slate-400 tabular-nums">
                      {idx + 1}
                    </td>
                    <td className="px-5 py-3 font-medium text-slate-900">
                      {idx === 0 && "🏆 "}
                      {a.agent_id}
                    </td>
                    <td className="px-5 py-3 text-slate-700 tabular-nums">
                      {a.total_calls}
                    </td>
                    <td className="px-5 py-3">
                      <ScoreBadge
                        score={a.average_score !== null ? Math.round(a.average_score) : null}
                      />
                    </td>
                    <td className="px-5 py-3 text-slate-700 tabular-nums">
                      {formatNumber(a.critical_errors_avg, 2)}
                    </td>
                    <td className="px-5 py-3 text-slate-500">
                      {formatDate(a.last_call_at)}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        to={`/agents/${encodeURIComponent(a.agent_id)}`}
                        className="text-sm font-medium text-slate-400 hover:text-indigo-600"
                        title="Hozircha mavjud emas"
                        onClick={(e) => e.preventDefault()}
                      >
                        Batafsil →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
