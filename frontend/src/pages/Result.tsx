import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { getResult } from "../api/client";
import IssueCard from "../components/IssueCard";
import ScoreCircle from "../components/ScoreCircle";
import Spinner from "../components/Spinner";
import StageScoresPanel from "../components/StageScoresPanel";
import StatusBadge from "../components/StatusBadge";
import type { CallRecord, IssueLevel } from "../types";
import { formatDate } from "../utils/format";

export default function Result() {
  const { callId = "" } = useParams<{ callId: string }>();
  const navigate = useNavigate();

  const [record, setRecord] = useState<CallRecord | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    setRecord(null);
    setError(null);

    async function load() {
      try {
        const data = await getResult(callId);
        if (mounted) setRecord(data);
      } catch (e) {
        if (!mounted) return;
        const msg =
          e instanceof Error
            ? (e as { response?: { status?: number } }).response?.status === 404
              ? `call_id="${callId}" topilmadi`
              : e.message
            : "Ma'lumot olinmadi";
        setError(msg);
      }
    }

    load();
    return () => {
      mounted = false;
    };
  }, [callId]);

  if (error) {
    return (
      <div className="space-y-4">
        <button
          onClick={() => navigate(-1)}
          className="text-sm font-medium text-slate-500 hover:text-slate-700"
        >
          ← Orqaga
        </button>
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      </div>
    );
  }

  if (!record) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-10">
        <Spinner label="Natija yuklanmoqda…" />
      </div>
    );
  }

  const analysis = record.analysis_json;
  const filteredIssues = (level: IssueLevel) =>
    analysis?.issues.filter((i) => i.level === level) ?? [];

  return (
    <div className="space-y-6">
      {/* Top bar */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-slate-700"
        >
          ← Orqaga
        </button>
        <div className="flex items-center gap-3 text-sm">
          <span className="text-slate-500">Holat:</span>
          <StatusBadge status={record.status} />
        </div>
      </div>

      {/* Header card */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col items-start gap-6 lg:flex-row lg:items-center">
          {analysis ? (
            <ScoreCircle score={analysis.score} size={170} />
          ) : (
            <div className="flex h-[170px] w-[170px] items-center justify-center rounded-full bg-slate-100 text-slate-400">
              ?
            </div>
          )}

          <div className="flex-1">
            <p className="font-mono text-xs text-slate-500">{record.call_id}</p>
            <h1 className="mt-1 text-2xl font-bold text-slate-900">
              {record.agent_id}
            </h1>

            {analysis && (
              <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
                <InfoBox label="Sotish ehtimoli" value={analysis.sale_probability} />
                <InfoBox label="Ishonch darajasi" value={analysis.confidence_level} />
                <InfoBox label="Til" value={analysis.language_detected} />
              </div>
            )}

            <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-slate-500 sm:grid-cols-4">
              <Detail label="Davomiylik" value={`${record.duration ?? "—"} s`} />
              <Detail label="Audio fayl" value={record.audio_path ?? "—"} mono />
              <Detail label="Yaratilgan" value={formatDate(record.created_at)} />
              <Detail label="Yangilangan" value={formatDate(record.updated_at)} />
            </div>
          </div>
        </div>

        {analysis && (
          <div className="mt-6 rounded-lg bg-slate-50 p-4">
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-slate-500">
              Umumiy xulosa
            </p>
            <p className="text-sm text-slate-800">{analysis.summary}</p>
          </div>
        )}

        {!analysis && record.error_message && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <p className="font-medium">Tahlil bajarilmadi</p>
            <p className="mt-1 break-words">{record.error_message}</p>
          </div>
        )}
      </div>

      {/* Stage scores (5 ta sotuv bosqichi) */}
      {analysis?.stage_scores && (
        <StageScoresPanel scores={analysis.stage_scores} />
      )}

      {/* Issues */}
      {analysis && (
        <div className="space-y-5">
          {filteredIssues("critical").length > 0 && (
            <Section
              title={`🚨 Jiddiy xatolar (${analysis.critical_count})`}
              issues={filteredIssues("critical")}
            />
          )}
          {filteredIssues("warning").length > 0 && (
            <Section
              title={`⚠️ Ogohlantirishlar (${analysis.warning_count})`}
              issues={filteredIssues("warning")}
            />
          )}
          {filteredIssues("tip").length > 0 && (
            <Section
              title={`💡 Tavsiyalar (${analysis.tip_count})`}
              issues={filteredIssues("tip")}
            />
          )}

          {/* Positive aspects */}
          {analysis.positive_aspects.length > 0 && (
            <div className="rounded-xl border border-green-200 bg-green-50 p-5 shadow-sm">
              <h3 className="text-base font-semibold text-green-900">
                ✅ Yaxshi tomonlar
              </h3>
              <ul className="mt-3 space-y-2">
                {analysis.positive_aspects.map((aspect, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2 text-sm text-green-800"
                  >
                    <span className="mt-0.5 text-green-600">•</span>
                    <span>{aspect}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Bottom nav */}
      <div className="flex items-center justify-between border-t border-slate-200 pt-4">
        <button
          onClick={() => navigate(-1)}
          className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          ← Orqaga
        </button>
        <Link
          to={`/agents`}
          className="text-sm font-medium text-indigo-600 hover:text-indigo-500"
        >
          Sotuvchilar statistikasi →
        </Link>
      </div>
    </div>
  );
}

function Section({ title, issues }: { title: string; issues: NonNullable<CallRecord["analysis_json"]>["issues"] }) {
  return (
    <div>
      <h3 className="mb-3 text-base font-semibold text-slate-900">{title}</h3>
      <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
        {issues.map((issue, idx) => (
          <IssueCard key={idx} issue={issue} />
        ))}
      </div>
    </div>
  );
}

function InfoBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md bg-slate-50 p-3">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-1 text-sm font-semibold text-slate-900">{value}</p>
    </div>
  );
}

function Detail({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wide text-slate-400">{label}</p>
      <p className={`mt-0.5 text-slate-700 ${mono ? "font-mono text-xs" : ""}`}>
        {value}
      </p>
    </div>
  );
}
