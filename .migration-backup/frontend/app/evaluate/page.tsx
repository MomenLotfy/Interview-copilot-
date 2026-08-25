"use client";

import { useState } from "react";
import { NavHeader } from "@/components/NavHeader";
import { ErrorPanel } from "@/components/ErrorPanel";
import { ScoreCard } from "@/components/ScoreCard";
import { RecordButton } from "@/components/RecordButton";
import { analyzeQuestion, evaluateAnswer, transcribeAudio, ApiError } from "@/lib/api";
import type { EvaluationResult, Language } from "@/lib/types";

type Step = "question" | "answer" | "scored";

export default function TrainingPage() {
  const [step, setStep] = useState<Step>("question");
  const [question, setQuestion] = useState("");
  const [questionWhisperLanguage, setQuestionWhisperLanguage] = useState<string | null>(null);
  const [referenceAnswer, setReferenceAnswer] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [userAnswer, setUserAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<EvaluationResult | null>(null);

  async function getReferenceAnswer(overrideQuestion?: string, overrideWhisperLanguage?: string | null) {
    const text = overrideQuestion ?? question;
    if (!text.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const analysis = await analyzeQuestion({
        transcript: text,
        mode: "detailed",
        whisperLanguage: overrideWhisperLanguage ?? questionWhisperLanguage,
      });
      setReferenceAnswer(analysis.answer);
      setLanguage(analysis.language);
      setStep("answer");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something unexpected went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function handleQuestionRecording(blob: Blob) {
    setError(null);
    try {
      const { transcript: text, whisper_language } = await transcribeAudio(blob);
      setQuestion(text);
      setQuestionWhisperLanguage(whisper_language);
      setTranscribing(false);
      getReferenceAnswer(text, whisper_language);
    } catch (err) {
      setTranscribing(false);
      setError(err instanceof ApiError ? err.message : "Transcription failed unexpectedly.");
    }
  }

  async function handleAnswerRecording(blob: Blob) {
    setError(null);
    try {
      const { transcript: text } = await transcribeAudio(blob);
      setUserAnswer(text);
      setTranscribing(false);
    } catch (err) {
      setTranscribing(false);
      setError(err instanceof ApiError ? err.message : "Transcription failed unexpectedly.");
    }
  }

  async function submitForScoring() {
    if (!userAnswer.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const scored = await evaluateAnswer({
        question,
        referenceAnswer,
        userAnswer,
        language,
      });
      setResult(scored);
      setStep("scored");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something unexpected went wrong.");
    } finally {
      setLoading(false);
    }
  }

  function startOver() {
    setStep("question");
    setQuestion("");
    setQuestionWhisperLanguage(null);
    setReferenceAnswer("");
    setUserAnswer("");
    setResult(null);
    setError(null);
  }

  const isArabic = language === "ar";

  return (
    <main className="min-h-screen">
      <NavHeader />

      <div className="mx-auto max-w-5xl px-6 py-10">
        <div className="mb-6">
          <h1 className="text-lg font-medium text-ink">Training mode</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Answer a question yourself — by voice or by typing — and get scored against a reference answer.
          </p>
        </div>

        {/* Step indicator — reads like a pipeline status line */}
        <div className="mb-6 flex items-center gap-2 font-mono text-[11px] uppercase tracking-wide text-ink-muted">
          <StepDot active={step === "question"} done={step !== "question"} label="question" />
          <span className="text-ink-faint">→</span>
          <StepDot active={step === "answer"} done={step === "scored"} label="your answer" />
          <span className="text-ink-faint">→</span>
          <StepDot active={step === "scored"} done={false} label="score" />
        </div>

        {step === "question" && (
          <div className="rounded-lg border border-border bg-panel shadow-panel">
            <div className="flex items-start gap-2 border-b border-border px-4 py-3 font-mono text-sm">
              <span className="mt-0.5 select-none text-ink-faint">$</span>
              <textarea
                value={question}
                onChange={(e) => {
                  setQuestion(e.target.value);
                  setQuestionWhisperLanguage(null);
                }}
                rows={3}
                placeholder="Tell me about a time you handled a production incident."
                className="flex-1 resize-none bg-transparent text-ink placeholder:text-ink-faint focus:outline-none"
                dir="auto"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <RecordButton
                onTranscribing={() => setTranscribing(true)}
                onResult={handleQuestionRecording}
                onError={(msg) => {
                  setTranscribing(false);
                  setError(msg);
                }}
                disabled={loading || transcribing}
              />
              <button
                type="button"
                onClick={() => getReferenceAnswer()}
                disabled={!question.trim() || loading || transcribing}
                className="rounded bg-cyan-dim/40 px-4 py-1.5 font-mono text-xs text-cyan border border-cyan-dim transition-colors hover:bg-cyan-dim/60 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {loading ? "preparing…" : "start"}
              </button>
            </div>
          </div>
        )}

        {step === "answer" && (
          <div className="space-y-4">
            <div className="rounded-lg border border-border bg-panel px-5 py-4 shadow-panel">
              <h2 className="mb-1 font-mono text-[11px] uppercase tracking-wide text-ink-muted">question</h2>
              <p dir="auto" className="text-sm text-ink">
                {question}
              </p>
            </div>

            <div className="rounded-lg border border-border bg-panel shadow-panel">
              <div className="border-b border-border px-4 py-3">
                <h2 className="font-mono text-[11px] uppercase tracking-wide text-ink-muted">
                  your answer — {isArabic ? "سجّل أو اكتب إجابتك" : "record or type your answer"}
                </h2>
              </div>
              <textarea
                value={userAnswer}
                onChange={(e) => setUserAnswer(e.target.value)}
                rows={5}
                placeholder={isArabic ? "إجابتك هنا..." : "Your answer here…"}
                dir="auto"
                className={`w-full resize-none bg-transparent px-4 py-3 text-sm text-ink placeholder:text-ink-faint focus:outline-none ${
                  isArabic ? "text-right font-arabic" : "text-left"
                }`}
              />
              <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
                <RecordButton
                  onTranscribing={() => setTranscribing(true)}
                  onResult={handleAnswerRecording}
                  onError={(msg) => {
                    setTranscribing(false);
                    setError(msg);
                  }}
                  disabled={loading || transcribing}
                />
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={startOver}
                    className="rounded border border-border px-3 py-1.5 font-mono text-xs text-ink-muted hover:text-ink"
                  >
                    start over
                  </button>
                  <button
                    type="button"
                    onClick={submitForScoring}
                    disabled={!userAnswer.trim() || loading || transcribing}
                    className="rounded bg-cyan-dim/40 px-4 py-1.5 font-mono text-xs text-cyan border border-cyan-dim transition-colors hover:bg-cyan-dim/60 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    {loading ? "scoring…" : "score my answer"}
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {step === "scored" && result && (
          <div className="space-y-4">
            <div className="rounded-lg border border-border bg-panel px-5 py-4 shadow-panel">
              <h2 className="mb-1 font-mono text-[11px] uppercase tracking-wide text-ink-muted">question</h2>
              <p dir="auto" className="text-sm text-ink">
                {question}
              </p>
            </div>
            <ScoreCard result={result} />
            <div className="flex justify-end">
              <button
                type="button"
                onClick={startOver}
                className="rounded border border-border px-3 py-1.5 font-mono text-xs text-ink-muted hover:text-ink"
              >
                try another question
              </button>
            </div>
          </div>
        )}

        {error && (
          <div className="mt-6">
            <ErrorPanel message={error} />
          </div>
        )}
      </div>
    </main>
  );
}

function StepDot({ active, done, label }: { active: boolean; done: boolean; label: string }) {
  const dotColor = done ? "bg-signal" : active ? "bg-cyan" : "bg-ink-faint";
  const textColor = done || active ? "text-ink" : "text-ink-faint";
  return (
    <span className={`flex items-center gap-1.5 ${textColor}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dotColor}`} />
      {label}
    </span>
  );
}
