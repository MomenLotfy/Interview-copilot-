"use client";

import { useState } from "react";
import { NavHeader } from "@/components/NavHeader";
import { ModeTabs } from "@/components/ModeTabs";
import { AnswerCard } from "@/components/AnswerCard";
import { ErrorPanel } from "@/components/ErrorPanel";
import { RecordButton } from "@/components/RecordButton";
import { analyzeQuestion, transcribeAudio, ApiError } from "@/lib/api";
import type { AnswerMode, InterviewAnswer } from "@/lib/types";

export default function AnalyzePage() {
  const [transcript, setTranscript] = useState("");
  const [whisperLanguage, setWhisperLanguage] = useState<string | null>(null);
  const [mode, setMode] = useState<AnswerMode>("short");
  const [loading, setLoading] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [answer, setAnswer] = useState<InterviewAnswer | null>(null);

  async function runAnalysis(overrideTranscript?: string, overrideWhisperLanguage?: string | null) {
    const text = overrideTranscript ?? transcript;
    if (!text.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const result = await analyzeQuestion({
        transcript: text,
        mode,
        whisperLanguage: overrideWhisperLanguage ?? whisperLanguage,
      });
      setAnswer(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something unexpected went wrong.");
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
      e.preventDefault();
      runAnalysis();
    }
  }

  async function handleRecordingResult(blob: Blob) {
    setError(null);
    try {
      const { transcript: text, whisper_language } = await transcribeAudio(blob);
      setTranscript(text);
      setWhisperLanguage(whisper_language);
      setTranscribing(false);
      // Auto-run analysis once transcription lands — that's the point of speaking
      // the question instead of typing it.
      runAnalysis(text, whisper_language);
    } catch (err) {
      setTranscribing(false);
      setError(err instanceof ApiError ? err.message : "Transcription failed unexpectedly.");
    }
  }

  return (
    <main className="min-h-screen">
      <NavHeader />

      <div className="mx-auto max-w-5xl px-6 py-10">
        <div className="mb-6">
          <h1 className="text-lg font-medium text-ink">Interview question console</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Speak or type a question the way an interviewer would ask it — in English or Arabic. Language is
            detected automatically.
          </p>
        </div>

        <div className="rounded-lg border border-border bg-panel shadow-panel">
          <div className="flex items-start gap-2 border-b border-border px-4 py-3 font-mono text-sm">
            <span className="mt-0.5 select-none text-ink-faint">$</span>
            <textarea
              value={transcript}
              onChange={(e) => {
                setTranscript(e.target.value);
                setWhisperLanguage(null); // typed edits override any prior mic-detected language
              }}
              onKeyDown={handleKeyDown}
              rows={3}
              placeholder="How would you troubleshoot a Kubernetes pod that keeps restarting?"
              className="flex-1 resize-none bg-transparent text-ink placeholder:text-ink-faint focus:outline-none"
              dir="auto"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
            <div className="flex items-center gap-3">
              <ModeTabs value={mode} onChange={setMode} />
              <RecordButton
                onTranscribing={() => setTranscribing(true)}
                onResult={handleRecordingResult}
                onError={(msg) => {
                  setTranscribing(false);
                  setError(msg);
                }}
                disabled={loading || transcribing}
              />
            </div>
            <button
              type="button"
              onClick={() => runAnalysis()}
              disabled={!transcript.trim() || loading || transcribing}
              className="rounded bg-cyan-dim/40 px-4 py-1.5 font-mono text-xs text-cyan border border-cyan-dim transition-colors hover:bg-cyan-dim/60 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {loading ? "analyzing…" : "run analysis  ⌘⏎"}
            </button>
          </div>
        </div>

        <div className="mt-6 space-y-6">
          {error && <ErrorPanel message={error} />}
          {answer && <AnswerCard answer={answer} />}
        </div>
      </div>
    </main>
  );
}
