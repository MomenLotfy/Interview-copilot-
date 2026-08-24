import type { AudioSourceKind } from "@/lib/audioSource";
import type { CopilotStatus } from "@/lib/useCopilot";

function IndicatorDot({ on }: { on: boolean }) {
  return (
    <span
      className={`h-2 w-2 rounded-full ${on ? "bg-signal shadow-[0_0_6px_2px_rgba(74,222,128,0.5)]" : "bg-ink-faint"}`}
      aria-hidden
    />
  );
}

export function CopilotStatusBar({
  status,
  audioSourceKind,
  audioActive,
}: {
  status: CopilotStatus;
  audioSourceKind: AudioSourceKind;
  audioActive: boolean;
}) {
  const listening = status === "listening" || status === "processing";

  return (
    <div className="flex flex-wrap items-center gap-4 font-mono text-[11px] uppercase tracking-wide text-ink-muted">
      <span className="flex items-center gap-1.5">
        <IndicatorDot on={audioActive && audioSourceKind === "microphone"} />
        microphone
      </span>
      <span className="flex items-center gap-1.5">
        <IndicatorDot on={audioActive && audioSourceKind === "system"} />
        system audio
      </span>
      <span className="flex items-center gap-1.5">
        <span
          className={`h-2 w-2 rounded-full ${
            status === "processing"
              ? "animate-pulse bg-amber"
              : listening
                ? "animate-pulse bg-coral"
                : "bg-ink-faint"
          }`}
          aria-hidden
        />
        {status === "processing" ? "processing" : listening ? "listening" : "idle"}
      </span>
      <span className="text-ink-faint">— audio is never recorded to disk or stored</span>
    </div>
  );
}
