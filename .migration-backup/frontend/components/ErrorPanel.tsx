export function ErrorPanel({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-coral-dim bg-coral-dim/20 px-5 py-4">
      <div className="mb-1 font-mono text-xs uppercase tracking-wide text-coral">request failed</div>
      <p className="text-sm text-ink">{message}</p>
    </div>
  );
}
