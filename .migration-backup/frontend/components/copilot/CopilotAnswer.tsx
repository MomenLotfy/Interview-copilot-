import { AnswerCard } from "@/components/AnswerCard";
import type { InterviewAnswer } from "@/lib/types";

export function CopilotAnswer({ answer, processing }: { answer: InterviewAnswer | null; processing: boolean }) {
  if (processing) {
    return (
      <div className="rounded-lg border border-border bg-panel px-5 py-8 text-center shadow-panel">
        <span className="font-mono text-xs uppercase tracking-wide text-amber">analyzing question…</span>
      </div>
    );
  }

  if (!answer) {
    return (
      <div className="rounded-lg border border-dashed border-border px-5 py-8 text-center">
        <span className="font-mono text-xs uppercase tracking-wide text-ink-faint">
          waiting for the next detected question
        </span>
      </div>
    );
  }

  return <AnswerCard answer={answer} />;
}
