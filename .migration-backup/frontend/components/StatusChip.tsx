type ChipTone = "amber" | "cyan" | "signal" | "coral" | "neutral";

const TONE_CLASSES: Record<ChipTone, string> = {
  amber: "bg-amber-dim/40 text-amber border border-amber-dim",
  cyan: "bg-cyan-dim/40 text-cyan border border-cyan-dim",
  signal: "bg-signal-dim/40 text-signal border border-signal-dim",
  coral: "bg-coral-dim/40 text-coral border border-coral-dim",
  neutral: "bg-panel-raised text-ink-muted border border-border",
};

export function StatusChip({ label, tone = "neutral" }: { label: string; tone?: ChipTone }) {
  return (
    <span
      className={`inline-flex items-center rounded px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${TONE_CLASSES[tone]}`}
    >
      {label}
    </span>
  );
}
