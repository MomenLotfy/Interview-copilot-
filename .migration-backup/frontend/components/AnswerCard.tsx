import type { InterviewAnswer } from "@/lib/types";
import { StatusChip } from "./StatusChip";

function CategoryChip({ answer }: { answer: InterviewAnswer }) {
  const tone = answer.type === "behavioral" ? "cyan" : "amber";
  return <StatusChip label={answer.category.replace("_", " ")} tone={tone} />;
}

export function AnswerCard({ answer }: { answer: InterviewAnswer }) {
  const isArabic = answer.language === "ar";

  return (
    <div className="rounded-lg border border-border bg-panel shadow-panel">
      {/* Status chip row — reads like a monitoring panel header */}
      <div className="flex flex-wrap items-center gap-2 border-b border-border px-5 py-3">
        <CategoryChip answer={answer} />
        {answer.subcategory && <StatusChip label={answer.subcategory.replace(/_/g, " ")} tone="neutral" />}
        <StatusChip label={answer.difficulty} tone="neutral" />
        <StatusChip label={answer.language === "ar" ? "العربية" : "english"} tone="neutral" />
        {answer.requires_star && <StatusChip label="STAR" tone="signal" />}
      </div>

      {/* Answer body */}
      <div
        dir={isArabic ? "rtl" : "ltr"}
        className={`px-5 py-4 leading-relaxed ${isArabic ? "text-right font-arabic" : "text-left"}`}
      >
        <p className="whitespace-pre-line text-[15px] text-ink">{answer.answer}</p>
      </div>

      {answer.strong_interview_point && (
        <div
          dir={isArabic ? "rtl" : "ltr"}
          className={`mx-5 mb-4 rounded border border-signal-dim bg-signal-dim/20 px-4 py-3 ${
            isArabic ? "text-right font-arabic" : "text-left"
          }`}
        >
          <span className="mr-2 font-mono text-xs uppercase tracking-wide text-signal">
            {isArabic ? "نقطة قوية" : "strong point"}
          </span>
          <span className="text-sm text-ink">{answer.strong_interview_point}</span>
        </div>
      )}

      <div className="grid gap-4 border-t border-border px-5 py-4 sm:grid-cols-3">
        <AnswerList
          title={isArabic ? "النقاط الأساسية" : "key points"}
          items={answer.key_points}
          tone="cyan"
          rtl={isArabic}
        />
        <AnswerList
          title={isArabic ? "أسئلة متابعة محتملة" : "likely follow-ups"}
          items={answer.follow_up_questions}
          tone="neutral"
          rtl={isArabic}
        />
        <AnswerList
          title={isArabic ? "أخطاء شائعة" : "common mistakes"}
          items={answer.common_mistakes}
          tone="coral"
          rtl={isArabic}
        />
      </div>
    </div>
  );
}

function AnswerList({
  title,
  items,
  tone,
  rtl,
}: {
  title: string;
  items: string[];
  tone: "cyan" | "coral" | "neutral";
  rtl: boolean;
}) {
  if (items.length === 0) return null;

  const markerColor = tone === "cyan" ? "text-cyan" : tone === "coral" ? "text-coral" : "text-ink-faint";

  return (
    <div dir={rtl ? "rtl" : "ltr"} className={rtl ? "text-right" : "text-left"}>
      <h3 className="mb-2 font-mono text-[11px] uppercase tracking-wide text-ink-muted">{title}</h3>
      <ul className="space-y-1.5">
        {items.map((item, i) => (
          <li key={i} className={`flex gap-2 text-sm text-ink-muted ${rtl ? "flex-row-reverse" : ""}`}>
            <span className={`mt-0.5 shrink-0 font-mono ${markerColor}`}>·</span>
            <span className={rtl ? "font-arabic" : ""}>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
