"use client";

import { useState } from "react";
import { ModeTabs } from "@/components/ModeTabs";
import { ErrorPanel } from "@/components/ErrorPanel";
import { AudioSourceSelector } from "./AudioSourceSelector";
import { CopilotStatusBar } from "./CopilotStatus";
import { TranscriptPanel } from "./TranscriptPanel";
import { CopilotAnswer } from "./CopilotAnswer";
import { useAudioSource } from "@/lib/useAudioSource";
import { useCopilot } from "@/lib/useCopilot";
import type { AnswerMode } from "@/lib/types";

export function CopilotConsole() {
  const [mode, setMode] =
    useState<AnswerMode>("short");

  const audioSource = useAudioSource();
  const copilot = useCopilot();

  const isRunning =
    copilot.status !== "idle" &&
    copilot.status !== "error";

  async function handleStart() {
    if (isRunning) {
      return;
    }

    console.log("[Copilot] Start requested:", {
      source: audioSource.kind,
      mode,
    });

    const stream = await audioSource.acquire(
      audioSource.kind
    );

    if (!stream) {
      return;
    }

    copilot.start(stream, mode);
  }

  function handleStop() {
    console.log("[Copilot] Stop requested.");

    copilot.stop();
    audioSource.release();
  }

  const combinedError =
    audioSource.error || copilot.error;

  return (
    <div className="space-y-6">
      <div className="rounded-lg border border-border bg-panel px-5 py-4 shadow-panel">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <AudioSourceSelector
            kind={audioSource.kind}
            onChange={audioSource.setKind}
            systemAudioSupported={
              audioSource.systemAudioSupported
            }
            disabled={isRunning}
          />

          <ModeTabs
            value={mode}
            onChange={setMode}
          />

          {isRunning ? (
            <button
              type="button"
              onClick={handleStop}
              className="rounded border border-coral-dim bg-coral-dim/40 px-4 py-1.5 font-mono text-xs text-coral transition-colors hover:bg-coral-dim/60"
            >
              stop copilot
            </button>
          ) : (
            <button
              type="button"
              onClick={handleStart}
              className="rounded border border-cyan-dim bg-cyan-dim/40 px-4 py-1.5 font-mono text-xs text-cyan transition-colors hover:bg-cyan-dim/60"
            >
              start copilot
            </button>
          )}
        </div>

        <div className="mt-4 border-t border-border pt-3">
          <CopilotStatusBar
            status={copilot.status}
            audioSourceKind={audioSource.kind}
            audioActive={audioSource.active}
          />
        </div>
      </div>

      {combinedError && (
        <ErrorPanel message={combinedError} />
      )}

      <TranscriptPanel
        transcript={copilot.transcript}
        whisperLanguage={copilot.whisperLanguage}
      />

      <CopilotAnswer
        answer={copilot.answer}
        processing={copilot.status === "processing"}
      />
    </div>
  );
}
