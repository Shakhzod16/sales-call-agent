import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getDashboardStats, getRecentCalls } from "../api/client";
import ScoreBadge from "../components/ScoreBadge";
import Spinner from "../components/Spinner";
import StatCard from "../components/StatCard";
import StatusBadge from "../components/StatusBadge";
import type { DashboardStats, RecentCall } from "../types";
import { formatDate, formatNumber } from "../utils/format";

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [calls, setCalls] = useState<RecentCall[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    async function load() {
      try {
        const [statsData, callsData] = await Promise.all([
          getDashboardStats(),
          getRecentCalls(10),
        ]);
        if (!mounted) return;
        setStats(statsData);
        setCalls(callsData);
      } catch (e) {
        if (!mounted) return;
        setError(e instanceof Error ? e.message : "Ma'lumot olinmadi");
      }
    }

    load();
    const interval = setInterval(load, 15000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
        <p className="text-sm text-slate-500">
          Qo'ng'iroqlar tahlili — bugungi umumiy ko'rinish
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Stat cards */}
      {!stats ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6">
          <Spinner label="Statistika yuklanmoqda…" />
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            icon="📞"
            title="Bugungi qo'ng'iroqlar"
            value={stats.today_calls}
            subtitle="bugun tahlil qilingan"
            accent="indigo"
          />
          <StatCard
            icon="📊"
            title="O'rtacha ball"
            value={stats.average_score !== null ? formatNumber(stats.average_score) : "—"}
            subtitle="100 dan"
            accent="green"
          />
          <StatCard
            icon="⚠️"
            title="Jiddiy xatolar"
            value={stats.critical_count}
            subtitle="bugun jami"
            accent="red"
          />
          <StatCard
            icon="🏆"
            title="Eng yaxshi sotuvchi"
            value={stats.top_agent ? stats.top_agent.agent_id : "—"}
            subtitle={
              stats.top_agent
                ? `${formatNumber(stats.top_agent.average_score)} ball, ${stats.top_agent.calls} ta`
                : "ma'lumot yo'q"
            }
            accent="amber"
          />
        </div>
      )}

      {/* Recent calls */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">
              Oxirgi qo'ng'iroqlar
            </h2>
            <p className="text-xs text-slate-500">Eng oxirgi 10 ta yozuv</p>
          </div>
          <Link
            to="/send"
            className="inline-flex items-center gap-2 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500"
          >
            + Yangi qo'ng'iroq
          </Link>
        </div>

        {calls === null ? (
          <div className="p-6">
            <Spinner label="Qo'ng'iroqlar yuklanmoqda…" />
          </div>
        ) : calls.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Hali qo'ng'iroqlar yo'q. Birinchi qo'ng'iroqni yuborib ko'ring.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-5 py-3 font-medium">Call ID</th>
                  <th className="px-5 py-3 font-medium">Sotuvchi</th>
                  <th className="px-5 py-3 font-medium">Ball</th>
                  <th className="px-5 py-3 font-medium">Holat</th>
                  <th className="px-5 py-3 font-medium">Sana</th>
                  <th className="px-5 py-3 font-medium text-right">Amal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {calls.map((c) => (
                  <tr key={c.call_id} className="hover:bg-slate-50">
                    <td className="px-5 py-3 font-mono text-xs text-slate-700">
                      {c.call_id}
                    </td>
                    <td className="px-5 py-3 text-slate-700">{c.agent_id}</td>
                    <td className="px-5 py-3">
                      <ScoreBadge score={c.score} />
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={c.status} />
                    </td>
                    <td className="px-5 py-3 text-slate-500">
                      {formatDate(c.created_at)}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        to={`/result/${encodeURIComponent(c.call_id)}`}
                        className="text-sm font-medium text-indigo-600 hover:text-indigo-500"
                      >
                        Ko'rish →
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
