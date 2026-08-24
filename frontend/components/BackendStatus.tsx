"use client";

import { useEffect, useState } from "react";

type Status = "checking" | "online" | "offline";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

const DOT_CLASSES: Record<Status, string> = {
  checking: "bg-ink-faint",
  online: "bg-signal shadow-[0_0_6px_2px_rgba(74,222,128,0.5)]",
  offline: "bg-coral shadow-[0_0_6px_2px_rgba(240,104,92,0.5)]",
};

const LABELS: Record<Status, string> = {
  checking: "checking backend…",
  online: "backend online",
  offline: "backend unreachable",
};

export function BackendStatus() {
  const [status, setStatus] = useState<Status>("checking");

  useEffect(() => {
    let cancelled = false;

    async function check() {
      try {
        const res = await fetch(`${API_BASE_URL}/api/health`, { cache: "no-store" });
        if (!cancelled) setStatus(res.ok ? "online" : "offline");
      } catch {
        if (!cancelled) setStatus("offline");
      }
    }

    check();
    const interval = setInterval(check, 15000);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, []);

  return (
    <div className="flex items-center gap-2 font-mono text-[11px] text-ink-muted">
      <span className={`h-2 w-2 rounded-full ${DOT_CLASSES[status]}`} aria-hidden />
      <span>{LABELS[status]}</span>
    </div>
  );
}
