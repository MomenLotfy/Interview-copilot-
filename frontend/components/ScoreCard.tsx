import type { EvaluationResult } from "@/lib/types";

function ScoreBar({ label, value }: { label: string; value: number }) {
  const pct = Math.max(0, Math.min(10, value)) * 10;
  const tone = value >= 7 ? "bg-signal" : value >= 4 ? "bg-amber" : "bg-coral";
  return (
    <div>
      <div className="mb-1 flex items-center justify-between font-mono text-[11px] uppercase tracking-wide text-ink-muted">
        <span>{label}</span>
        <span className="text-ink">{value}/10</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-panel-raised">
        <div className={`h-full rounded-full ${tone}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

function ScoreList({ title, items, tone }: { title: string; items: string[]; tone: "signal" | "coral" }) {
  if (items.length === 0) return null;
  const dot = tone === "signal" ? "text-signal" : "text-coral";
  return (
    <div>
      <h3 className="mb-2 font-mono text-[11px] uppercase tracking-wide text-ink-muted">{title}</h3>
      <ul className="space-y-1.5">
        {items.map((item, i) => (
          <li key={i} className="flex gap-2 text-sm text-ink-muted">
            <span className={`mt-0.5 shrink-0 font-mono ${dot}`}>·</span>
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function ScoreCard({ result }: { result: EvaluationResult }) {
  const overallTone = result.score >= 7 ? "text-signal" : result.score >= 4 ? "text-amber" : "text-coral";

  return (
    <div className="rounded-lg border border-border bg-panel shadow-panel">
      <div className="flex items-center justify-between border-b border-border px-5 py-4">
        <span className="font-mono text-xs uppercase tracking-wide text-ink-muted">interview readiness</span>
        <span className={`font-mono text-2xl font-semibold ${overallTone}`}>{result.score}/10</span>
      </div>

      <div className="grid gap-4 border-b border-border px-5 py-4 sm:grid-cols-3">
        <ScoreBar label="technical" value={result.technical_correctness} />
        <ScoreBar label="completeness" value={result.completeness} />
        <ScoreBar label="communication" value={result.communication} />
      </div>

      <div className="grid gap-4 border-b border-border px-5 py-4 sm:grid-cols-2">
        <ScoreList title="strengths" items={result.strengths} tone="signal" />
        <ScoreList title="improvements" items={result.improvements} tone="coral" />
        <ScoreList title="covered" items={result.key_points_covered} tone="signal" />
        <ScoreList title="missing" items={result.missing_points} tone="coral" />
      </div>

      <div className="px-5 py-4">
        <h3 className="mb-2 font-mono text-[11px] uppercase tracking-wide text-cyan">a stronger version</h3>
        <p className="whitespace-pre-line text-sm leading-relaxed text-ink">{result.better_answer}</p>
      </div>
    </div>
  );
}
