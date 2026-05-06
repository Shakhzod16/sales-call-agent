import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { getResult, sendCall } from "../api/client";
import IssueCard from "../components/IssueCard";
import ScoreCircle from "../components/ScoreCircle";
import Spinner from "../components/Spinner";
import StageScoresPanel from "../components/StageScoresPanel";
import type { Analysis, WebhookPayload } from "../types";

type InputMode = "audio" | "text";

interface FormState {
  call_id: string;
  agent_id: string;
  agent_name: string;
  audio_path: string;
  transcript: string;
  duration: string;
  customer_phone: string;
}

const TRANSCRIPT_PLACEHOLDER = `Sotuvchi: Assalomu alaykum...
Mijoz: Ha, eshityapman...
Sotuvchi: ...`;

const initialForm: FormState = {
  call_id: "",
  agent_id: "",
  agent_name: "",
  audio_path: "/tmp/test.mp3",
  transcript: "",
  duration: "180",
  customer_phone: "",
};

type Phase = "idle" | "sending" | "waiting" | "loading_result" | "done" | "error";

export default function SendCall() {
  const navigate = useNavigate();

  const [mode, setMode] = useState<InputMode>("audio");
  const [form, setForm] = useState<FormState>({
    ...initialForm,
    call_id: `call-${Date.now()}`,
  });
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [resultCallId, setResultCallId] = useState<string | null>(null);

  function handleChange(key: keyof FormState) {
    return (
      e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
    ) => {
      setForm((f) => ({ ...f, [key]: e.target.value }));
    };
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setAnalysis(null);
    setResultCallId(null);

    const callId = form.call_id.trim();
    const agentId = form.agent_id.trim();

    if (!callId || !agentId) {
      setError("call_id va agent_id majburiy maydonlar");
      return;
    }

    const payload: WebhookPayload = {
      call_id: callId,
      agent_id: agentId,
      duration: form.duration ? Number(form.duration) : null,
      agent_name: form.agent_name.trim() || null,
      customer_phone: form.customer_phone.trim() || null,
    };

    if (mode === "audio") {
      const audio = form.audio_path.trim();
      if (!audio) {
        setError("Audio rejimda audio_path majburiy");
        return;
      }
      payload.audio_path = audio;
    } else {
      const transcript = form.transcript.trim();
      if (transcript.length < 30) {
        setError("Matn juda qisqa — kamida 30 belgi yozing (Sotuvchi/Mijoz dialogi)");
        return;
      }
      payload.transcript = transcript;
    }

    try {
      setPhase("sending");
      await sendCall(payload);

      setPhase("waiting");
      // Matn rejimda Whisper o'tkazib yuboriladi → tezroq tayyor (2-3s yetadi),
      // audio rejimda mock Whisper 2s delay qo'shadi → 4s xavfsiz oraliq.
      const waitMs = mode === "text" ? 2500 : 4000;
      await new Promise((r) => setTimeout(r, waitMs));

      setPhase("loading_result");
      const record = await getResult(callId);

      if (record.analysis_json) {
        setAnalysis(record.analysis_json);
        setResultCallId(callId);
        setPhase("done");
      } else {
        setError(
          record.error_message ||
            "Tahlil hali tayyor emas yoki xato yuz berdi. Bir oz keyin qayta urining.",
        );
        setPhase("error");
      }
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Server bilan bog'lanishda xato yuz berdi",
      );
      setPhase("error");
    }
  }

  const isBusy = phase === "sending" || phase === "waiting" || phase === "loading_result";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Qo'ng'iroq yuborish</h1>
        <p className="text-sm text-slate-500">
          Audio fayl yoki tayyor matn orqali yangi qo'ng'iroqni tahlilga yuboring
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Form */}
        <form
          onSubmit={handleSubmit}
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          {/* Tabs */}
          <div className="mb-5 flex gap-1 rounded-lg bg-slate-100 p-1">
            <TabButton
              active={mode === "audio"}
              onClick={() => setMode("audio")}
              icon="🎙️"
              label="Audio fayl"
            />
            <TabButton
              active={mode === "text"}
              onClick={() => setMode("text")}
              icon="💬"
              label="Matn suhbat"
            />
          </div>

          <div className="space-y-4">
            <Field
              label="Call ID"
              required
              value={form.call_id}
              onChange={handleChange("call_id")}
              placeholder="call-12345"
              disabled={isBusy}
            />
            <Field
              label="Sotuvchi ismi"
              value={form.agent_name}
              onChange={handleChange("agent_name")}
              placeholder="Bekzod Aliyev"
              disabled={isBusy}
            />
            <Field
              label="Agent ID"
              required
              value={form.agent_id}
              onChange={handleChange("agent_id")}
              placeholder="agent-001"
              disabled={isBusy}
            />

            {mode === "audio" ? (
              <Field
                label="Audio fayl yo'li"
                required
                value={form.audio_path}
                onChange={handleChange("audio_path")}
                placeholder="/tmp/test.mp3"
                disabled={isBusy}
              />
            ) : (
              <label className="block">
                <span className="mb-1 flex items-center justify-between text-sm font-medium text-slate-700">
                  <span>
                    Suhbat matni <span className="text-red-500">*</span>
                  </span>
                  <span className="text-xs font-normal text-slate-400">
                    {form.transcript.length} belgi
                    {form.transcript.length > 0 && form.transcript.length < 30 && (
                      <span className="ml-2 text-amber-600">— kamida 30 belgi</span>
                    )}
                  </span>
                </span>
                <textarea
                  value={form.transcript}
                  onChange={handleChange("transcript")}
                  placeholder={TRANSCRIPT_PLACEHOLDER}
                  required
                  disabled={isBusy}
                  className="block w-full resize-y rounded-md border border-slate-300 px-3 py-2 font-mono text-xs leading-relaxed shadow-sm transition focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:bg-slate-50"
                  style={{ minHeight: 200 }}
                />
                <span className="mt-1 block text-xs text-slate-500">
                  Matn rejimda Whisper o'tkazib yuboriladi va to'g'ridan-to'g'ri Claude tahliliga uzatiladi
                </span>
              </label>
            )}

            <div className="grid grid-cols-2 gap-3">
              <Field
                label="Davomiylik (soniya)"
                type="number"
                value={form.duration}
                onChange={handleChange("duration")}
                placeholder="180"
                disabled={isBusy}
              />
              <Field
                label="Mijoz telefoni"
                value={form.customer_phone}
                onChange={handleChange("customer_phone")}
                placeholder="+998901234567"
                disabled={isBusy}
              />
            </div>
          </div>

          <div className="mt-6 flex items-center justify-between gap-3">
            <button
              type="button"
              onClick={() =>
                setForm({ ...initialForm, call_id: `call-${Date.now()}` })
              }
              className="text-sm font-medium text-slate-500 hover:text-slate-700 disabled:text-slate-300"
              disabled={isBusy}
            >
              Tozalash
            </button>
            <button
              type="submit"
              disabled={isBusy}
              className="inline-flex items-center gap-2 rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:bg-slate-400"
            >
              {isBusy ? <Spinner size={16} /> : "📤"}
              Yuborish
            </button>
          </div>
        </form>

        {/* Result panel */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          {phase === "idle" && (
            <div className="flex h-full flex-col items-center justify-center py-10 text-center text-slate-400">
              <div className="text-5xl">{mode === "audio" ? "🎙️" : "💬"}</div>
              <p className="mt-3 text-sm">
                Forma to'ldiring va "Yuborish" tugmasini bosing — natija shu yerda paydo bo'ladi
              </p>
              <p className="mt-2 text-xs">
                Joriy rejim:{" "}
                <span className="font-medium text-slate-600">
                  {mode === "audio" ? "Audio fayl (Whisper)" : "Matn suhbat (to'g'ridan Claude)"}
                </span>
              </p>
            </div>
          )}

          {phase === "sending" && (
            <PhaseStatus icon="📤" label="Webhook yuborilmoqda…" progress={20} />
          )}

          {phase === "waiting" && (
            <PhaseStatus
              icon="🔄"
              label={
                mode === "text"
                  ? "Tahlil qilinmoqda… (Claude → DB)"
                  : "Tahlil qilinmoqda… (Whisper → Claude → DB)"
              }
              progress={70}
            />
          )}

          {phase === "loading_result" && (
            <PhaseStatus icon="📥" label="Natija yuklanmoqda…" progress={95} />
          )}

          {phase === "error" && error && (
            <div className="space-y-3">
              <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                <p className="font-medium">Xato yuz berdi</p>
                <p className="mt-1 break-words">{error}</p>
              </div>
              <button
                onClick={() => setPhase("idle")}
                className="text-sm font-medium text-indigo-600 hover:text-indigo-500"
              >
                ← Yangi qo'ng'iroq
              </button>
            </div>
          )}

          {phase === "done" && analysis && (
            <div className="space-y-5">
              <div className="flex items-center gap-5">
                <ScoreCircle score={analysis.score} size={120} />
                <div>
                  <p className="text-sm text-slate-500">Sotish ehtimoli</p>
                  <p className="text-lg font-semibold text-slate-900">
                    {analysis.sale_probability}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Ishonch: {analysis.confidence_level}
                  </p>
                </div>
              </div>

              <div>
                <p className="text-sm text-slate-700">{analysis.summary}</p>
              </div>

              {analysis.stage_scores && (
                <StageScoresPanel scores={analysis.stage_scores} />
              )}

              <div className="grid grid-cols-3 gap-2 text-center text-sm">
                <Stat label="Jiddiy" value={analysis.critical_count} color="text-red-600" />
                <Stat label="Ogohl." value={analysis.warning_count} color="text-yellow-600" />
                <Stat label="Tavsiya" value={analysis.tip_count} color="text-green-600" />
              </div>

              {analysis.issues.slice(0, 2).map((issue, idx) => (
                <IssueCard key={idx} issue={issue} />
              ))}

              {resultCallId && (
                <button
                  onClick={() => navigate(`/result/${encodeURIComponent(resultCallId)}`)}
                  className="w-full rounded-md border border-indigo-200 bg-indigo-50 px-3 py-2 text-sm font-medium text-indigo-700 hover:bg-indigo-100"
                >
                  To'liq natijani ko'rish →
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

interface TabButtonProps {
  active: boolean;
  onClick: () => void;
  icon: string;
  label: string;
}

function TabButton({ active, onClick, icon, label }: TabButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        "flex flex-1 items-center justify-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition",
        active
          ? "bg-white text-indigo-700 shadow-sm"
          : "text-slate-600 hover:text-slate-900",
      ].join(" ")}
    >
      <span>{icon}</span>
      <span>{label}</span>
    </button>
  );
}

interface FieldProps {
  label: string;
  required?: boolean;
  type?: string;
  value: string;
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void;
  placeholder?: string;
  disabled?: boolean;
}

function Field({
  label,
  required,
  type = "text",
  value,
  onChange,
  placeholder,
  disabled,
}: FieldProps) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-slate-700">
        {label} {required && <span className="text-red-500">*</span>}
      </span>
      <input
        type={type}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        required={required}
        disabled={disabled}
        className="block w-full rounded-md border border-slate-300 px-3 py-2 text-sm shadow-sm transition focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 disabled:bg-slate-50 disabled:text-slate-500"
      />
    </label>
  );
}

function PhaseStatus({ icon, label, progress }: { icon: string; label: string; progress: number }) {
  return (
    <div className="flex h-full flex-col items-center justify-center py-10">
      <div className="text-5xl">{icon}</div>
      <p className="mt-3 text-sm font-medium text-slate-700">{label}</p>
      <div className="mt-4 h-1.5 w-48 overflow-hidden rounded-full bg-slate-100">
        <div
          className="h-full rounded-full bg-indigo-600 transition-all duration-500"
          style={{ width: `${progress}%` }}
        />
      </div>
    </div>
  );
}

function Stat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="rounded-md bg-slate-50 p-3">
      <p className={`text-xl font-bold ${color}`}>{value}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </div>
  );
}
