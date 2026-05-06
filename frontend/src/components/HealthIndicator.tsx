import { useEffect, useState } from "react";
import { checkHealth } from "../api/client";

type Status = "checking" | "ok" | "down";

export default function HealthIndicator() {
  const [status, setStatus] = useState<Status>("checking");
  const [version, setVersion] = useState<string>("");

  useEffect(() => {
    let mounted = true;

    async function ping() {
      try {
        const data = await checkHealth();
        if (!mounted) return;
        setStatus("ok");
        setVersion(data.version);
      } catch {
        if (!mounted) return;
        setStatus("down");
      }
    }

    ping();
    const interval = setInterval(ping, 10000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  const config = {
    checking: { color: "bg-slate-400", text: "Tekshirilmoqda…", pulse: true },
    ok: { color: "bg-green-500", text: `Server ishlayapti${version ? " · v" + version : ""}`, pulse: true },
    down: { color: "bg-red-500", text: "Server javob bermayapti", pulse: false },
  }[status];

  return (
    <div className="flex items-center gap-2 text-sm">
      <span className="relative flex h-2.5 w-2.5">
        {config.pulse && (
          <span
            className={`absolute inline-flex h-full w-full animate-ping rounded-full opacity-75 ${config.color}`}
          />
        )}
        <span className={`relative inline-flex h-2.5 w-2.5 rounded-full ${config.color}`} />
      </span>
      <span className="font-medium text-slate-600">{config.text}</span>
    </div>
  );
}
