"use client";

import type { AudioSourceKind } from "@/lib/audioSource";

export function AudioSourceSelector({
  kind,
  onChange,
  systemAudioSupported,
  disabled = false,
}: {
  kind: AudioSourceKind;
  onChange: (kind: AudioSourceKind) => void;
  systemAudioSupported: boolean;
  disabled?: boolean;
}) {
  return (
    <div className="flex items-center gap-2 font-mono text-xs">
      <button
        type="button"
        onClick={() => onChange("microphone")}
        disabled={disabled}
        className={`rounded border px-2.5 py-1 transition-colors ${
          disabled
            ? "cursor-not-allowed opacity-40"
            : ""
        } ${
          kind === "microphone"
            ? "border-cyan-dim bg-cyan-dim/30 text-cyan"
            : "border-border bg-panel text-ink-muted hover:text-ink"
        }`}
        aria-pressed={kind === "microphone"}
      >
        --mic
      </button>

      <button
        type="button"
        onClick={() => onChange("system")}
        disabled={disabled || !systemAudioSupported}
        title={
          systemAudioSupported
            ? "Share a browser tab with audio"
            : "System audio is not available in this browser"
        }
        className={`rounded border px-2.5 py-1 transition-colors ${
          disabled || !systemAudioSupported
            ? "cursor-not-allowed opacity-40"
            : ""
        } ${
          kind === "system"
            ? "border-cyan-dim bg-cyan-dim/30 text-cyan"
            : "border-border bg-panel text-ink-muted hover:text-ink"
        }`}
        aria-pressed={kind === "system"}
      >
        --system-audio
      </button>

      {!systemAudioSupported && (
        <span className="text-[11px] text-ink-faint">
          system audio unavailable — use mic
        </span>
      )}

      {systemAudioSupported && (
        <span className="text-[11px] text-ink-faint">
          Chrome tab + Share audio
        </span>
      )}
    </div>
  );
}
