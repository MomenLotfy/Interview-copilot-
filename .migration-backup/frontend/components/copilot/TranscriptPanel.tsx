export function TranscriptPanel({ transcript, whisperLanguage }: { transcript: string; whisperLanguage: string | null }) {
  return (
    <div className="rounded-lg border border-border bg-panel shadow-panel">
      <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
        <h2 className="font-mono text-[11px] uppercase tracking-wide text-ink-muted">transcript</h2>
        {whisperLanguage && (
          <span className="font-mono text-[11px] text-ink-faint">detected: {whisperLanguage}</span>
        )}
      </div>
      <div className="min-h-[64px] px-4 py-3" dir="auto">
        {transcript ? (
          <p className="text-sm leading-relaxed text-ink">{transcript}</p>
        ) : (
          <p className="text-sm text-ink-faint">Waiting for speech…</p>
        )}
      </div>
    </div>
  );
}
