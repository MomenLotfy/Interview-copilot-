"use client";

import { useRecorder } from "@/lib/useRecorder";

export function RecordButton({
  onTranscribing,
  onResult,
  onError,
  disabled,
}: {
  onTranscribing: () => void;
  onResult: (blob: Blob) => void;
  onError: (message: string) => void;
  disabled?: boolean;
}) {
  const { state, error, isSupported, start, stop } = useRecorder();

  async function handleClick() {
    if (state === "idle") {
      await start();
      return;
    }
    if (state === "recording") {
      onTranscribing();
      const blob = await stop();
      if (blob) {
        onResult(blob);
      } else {
        onError("No audio was captured — try holding the recording a bit longer.");
      }
    }
  }

  if (!isSupported) {
    return (
      <span className="font-mono text-[11px] text-ink-faint" title="Microphone recording isn't supported here">
        mic unavailable
      </span>
    );
  }

  const recording = state === "recording";
  const processing = state === "processing";

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={handleClick}
        disabled={disabled || processing}
        className={`flex items-center gap-2 rounded border px-3 py-1.5 font-mono text-xs transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${
          recording
            ? "border-coral-dim bg-coral-dim/40 text-coral"
            : "border-border bg-panel text-ink-muted hover:text-ink"
        }`}
      >
        <span
          className={`h-2 w-2 rounded-full ${
            recording ? "animate-pulse bg-coral" : processing ? "bg-amber" : "bg-ink-faint"
          }`}
          aria-hidden
        />
        {recording ? "stop recording" : processing ? "transcribing…" : "record"}
      </button>
      {error && <span className="text-xs text-coral">{error}</span>}
    </div>
  );
}
