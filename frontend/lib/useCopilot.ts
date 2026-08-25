"use client";

import { useCallback, useRef, useState } from "react";
import { analyzeQuestion, transcribeAudio, ApiError } from "./api";
import { detectQuestion } from "./copilotService";
import type { AnswerMode, InterviewAnswer } from "./types";

const SEGMENT_MS = 4000;

export type CopilotStatus = "idle" | "listening" | "processing" | "error";

function pickSupportedMimeType(): string | undefined {
  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/mp4",
    "audio/ogg;codecs=opus",
  ];

  if (typeof MediaRecorder === "undefined") {
    return undefined;
  }

  return candidates.find((type) =>
    MediaRecorder.isTypeSupported(type)
  );
}

function recordSegment(
  stream: MediaStream,
  durationMs: number
): Promise<Blob | null> {
  return new Promise((resolve) => {
    const mimeType = pickSupportedMimeType();

    let recorder: MediaRecorder;

    try {
      recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);
    } catch {
      resolve(null);
      return;
    }

    const chunks: Blob[] = [];

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        chunks.push(event.data);
      }
    };

    recorder.onstop = () => {
      const blob = new Blob(chunks, {
        type: recorder.mimeType || "audio/webm",
      });

      resolve(blob.size > 0 ? blob : null);
    };

    recorder.onerror = () => {
      resolve(null);
    };

    try {
      recorder.start();
    } catch {
      resolve(null);
      return;
    }

    setTimeout(() => {
      if (recorder.state !== "inactive") {
        recorder.stop();
      }
    }, durationMs);
  });
}

/**
 * Prevent Whisper from causing obvious duplicated chunks.
 *
 * Examples:
 *   "you" + "you"              -> "you"
 *   "what is docker" +
 *   "what is docker and why"   -> "what is docker and why"
 */
function mergeTranscript(
  current: string,
  incoming: string
): string {
  const next = incoming.trim();

  if (!next) {
    return current;
  }

  if (!current) {
    return next;
  }

  const currentWords = current.split(/\s+/);
  const nextWords = next.split(/\s+/);

  // Exact duplicate segment.
  if (current.trim().toLowerCase() === next.toLowerCase()) {
    return current;
  }

  // If the incoming transcript is already contained in the end
  // of the current transcript, don't append it.
  const maxOverlap = Math.min(
    currentWords.length,
    nextWords.length
  );

  for (let size = maxOverlap; size >= 1; size--) {
    const currentTail = currentWords
      .slice(-size)
      .join(" ")
      .toLowerCase();

    const nextHead = nextWords
      .slice(0, size)
      .join(" ")
      .toLowerCase();

    if (currentTail === nextHead) {
      return [
        current,
        ...nextWords.slice(size),
      ]
        .join(" ")
        .trim();
    }
  }

  return `${current} ${next}`.trim();
}

function isOnlyRepeatedShortWord(text: string): boolean {
  const words = text
    .trim()
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean);

  if (words.length < 2) {
    return false;
  }

  const first = words[0];

  return (
    first.length <= 5 &&
    words.every((word) => word === first)
  );
}

export function useCopilot() {
  const [status, setStatus] = useState<CopilotStatus>("idle");
  const [transcript, setTranscript] = useState("");
  const [whisperLanguage, setWhisperLanguage] = useState<string | null>(
    null
  );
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

        if (!runningRef.current) {
          break;
        }

        if (!blob) {
          continue;
        }

        let segmentText = "";
        let segmentLanguage: string | null = null;

        try {
          const result = await transcribeAudio(blob);

          segmentText = result.transcript.trim();
          segmentLanguage = result.whisper_language;
        } catch {
          // Whisper can legitimately return no speech for a silent segment.
          continue;
        }

        if (!runningRef.current) {
          break;
        }

        if (!segmentText) {
          continue;
        }

        /*
         * Ignore obvious Whisper noise such as:
         *
         *   You
         *   You
         *   You
         *
         * without throwing away normal sentences.
         */
        if (
          isOnlyRepeatedShortWord(segmentText) &&
          bufferRef.current.trim() === ""
        ) {
          continue;
        }

        const merged = mergeTranscript(
          bufferRef.current,
          segmentText
        );

        bufferRef.current = merged;

        if (segmentLanguage) {
          setWhisperLanguage(segmentLanguage);
        }

        setTranscript(bufferRef.current);

        const { verdict } = detectQuestion(
          bufferRef.current
        );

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
            setError(
              err instanceof ApiError
                ? err.message
                : "Analysis failed unexpectedly."
            );
          } finally {
            if (runningRef.current) {
              setStatus("listening");
            }
          }
        }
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

      void loop(stream, mode);
    },
    [clearBuffer, loop]
  );

  return {
    status,
    transcript,
    whisperLanguage,
    answer,
    error,
    start,
    stop,
  };
}
