import type { AnswerMode } from "@/lib/types";

const MODES: { value: AnswerMode; label: string }[] = [
  { value: "short", label: "--short" },
  { value: "detailed", label: "--detailed" },
  { value: "star", label: "--star" },
];

export function ModeTabs({
  value,
  onChange,
}: {
  value: AnswerMode;
  onChange: (mode: AnswerMode) => void;
}) {
  return (
    <div className="flex gap-2 font-mono text-xs">
      {MODES.map((mode) => (
        <button
          key={mode.value}
          type="button"
          onClick={() => onChange(mode.value)}
          className={`rounded border px-2.5 py-1 transition-colors ${
            value === mode.value
              ? "border-cyan-dim bg-cyan-dim/30 text-cyan"
              : "border-border bg-panel text-ink-muted hover:text-ink"
          }`}
          aria-pressed={value === mode.value}
        >
          {mode.label}
        </button>
      ))}
    </div>
  );
}
