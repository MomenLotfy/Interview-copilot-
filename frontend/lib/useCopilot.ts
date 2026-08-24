"use client";

import { useCallback, useRef, useState } from "react";
import { analyzeQuestion, transcribeAudio, ApiError } from "./api";
import { detectQuestion } from "./copilotService";
import type { AnswerMode, InterviewAnswer } from "./types";

// How long each recorded segment is before it gets transcribed. Short enough
// that a finished question surfaces quickly after the interviewer stops
// talking; long enough that Whisper gets a reasonable amount of audio per
// call instead of firing constantly. Not real voice-activity detection —
// deliberately simple for the MVP, per the "short processing delay, not a
// call on every word" requirement.
const SEGMENT_MS = 4000;

export type CopilotStatus = "idle" | "listening" | "processing" | "error";

function pickSupportedMimeType(): string | undefined {
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];
  if (typeof MediaRecorder === "undefined") return undefined;
  return candidates.find((type) => MediaRecorder.isTypeSupported(type));
}

function recordSegment(stream: MediaStream, durationMs: number): Promise<Blob | null> {
  return new Promise((resolve) => {
    const mimeType = pickSupportedMimeType();
    const recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
    const chunks: Blob[] = [];

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunks.push(event.data);
    };
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      resolve(blob.size > 0 ? blob : null);
    };
    recorder.onerror = () => resolve(null);

    try {
      recorder.start();
    } catch {
      resolve(null);
      return;
    }

    setTimeout(() => {
      if (recorder.state !== "inactive") recorder.stop();
    }, durationMs);
  });
}

export function useCopilot() {
  const [status, setStatus] = useState<CopilotStatus>("idle");
  const [transcript, setTranscript] = useState("");
  const [whisperLanguage, setWhisperLanguage] = useState<string | null>(null);
  const [answer, setAnswer] = useState<InterviewAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);

  const runningRef = useRef(false);
  const bufferRef = useRef("");

  const clearBuffer = useCallback(() => {
    bufferRef.current = "";
    setTranscript("");
  }, []);

  const stop = useCallback(() => {
    runningRef.current = false;
    clearBuffer();
    setStatus("idle");
  }, [clearBuffer]);

  const loop = useCallback(
    async (stream: MediaStream, mode: AnswerMode) => {
      while (runningRef.current) {
        const blob = await recordSegment(stream, SEGMENT_MS);
        if (!runningRef.current) break;
        if (!blob) continue; // nothing captured this cycle — keep listening

        let segmentText = "";
        let segmentLanguage: string | null = null;
        try {
          const result = await transcribeAudio(blob);
          segmentText = result.transcript;
          segmentLanguage = result.whisper_language;
        } catch {
          // Silence between sentences produces "no speech detected" from
          // Whisper constantly — that's expected while listening, not an
          // error worth surfacing. Real connectivity errors will keep
          // recurring every segment; if that turns out to be too noisy in
          // practice, this is the place to add a consecutive-failure counter.
          continue;
        }
        if (!runningRef.current) break;
        if (!segmentText.trim()) continue;

        bufferRef.current = bufferRef.current ? `${bufferRef.current} ${segmentText}`.trim() : segmentText;
        if (segmentLanguage) setWhisperLanguage(segmentLanguage);
        setTranscript(bufferRef.current);

        const { verdict } = detectQuestion(bufferRef.current);

        if (verdict === "transition") {
          clearBuffer();
          continue;
        }

        if (verdict === "question") {
          const questionText = bufferRef.current;
          clearBuffer();
          setStatus("processing");
          try {
            const result = await analyzeQuestion({
              transcript: questionText,
              mode,
              whisperLanguage: segmentLanguage,
            });
            setAnswer(result);
            setError(null);
          } catch (err) {
            setError(err instanceof ApiError ? err.message : "Analysis failed unexpectedly.");
          } finally {
            if (runningRef.current) setStatus("listening");
          }
        }
        // verdict === "pending" -> keep looping; buffer keeps growing (capped inside detectQuestion)
      }
    },
    [clearBuffer]
  );

  const start = useCallback(
    (stream: MediaStream, mode: AnswerMode) => {
      setError(null);
      setAnswer(null);
      clearBuffer();
      runningRef.current = true;
      setStatus("listening");
      loop(stream, mode);
    },
    [clearBuffer, loop]
  );

  return { status, transcript, whisperLanguage, answer, error, start, stop };
}
