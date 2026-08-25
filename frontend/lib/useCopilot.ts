"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { analyzeQuestion, transcribeAudio, ApiError } from "./api";
import { detectQuestion } from "./copilotService";
import type { AnswerMode, InterviewAnswer } from "./types";

const SEGMENT_MS = 4000;

export type CopilotStatus = "idle" | "listening" | "processing" | "error";

/**
 * Pick the first MediaRecorder MIME type this browser actually supports.
 * WebM/Opus is the common case (Chrome, Edge, recent Firefox); Safari uses
 * MP4. The recorder is created without a preferred type on browsers that
 * accept none of these, which still works in practice.
 */
function pickSupportedMimeType(): string | undefined {
  if (typeof MediaRecorder === "undefined") {
    return undefined;
  }

  const candidates = [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/mp4",
    "audio/ogg;codecs=opus",
  ];

  return candidates.find((type) => MediaRecorder.isTypeSupported(type));
}

function recordSegment(
  stream: MediaStream,
  durationMs: number,
  signal: { cancelled: boolean }
): Promise<Blob | null> {
  return new Promise((resolve) => {
    if (signal.cancelled) {
      resolve(null);
      return;
    }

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
      if (signal.cancelled) {
        resolve(null);
        return;
      }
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
        try {
          recorder.stop();
        } catch {
          resolve(null);
        }
      }
    }, durationMs);
  });
}

/**
 * Normalize a transcript segment for dedup.
 *
 * - Collapses internal whitespace.
 * - Lowercases for comparison only.
 * - Removes consecutive duplicate words ("you you you you" -> "you") —
 *   this is the single most common Whisper noise pattern on silence
 *   or when the same word is picked up across overlapping segments.
 *   We do NOT collapse all repetitions, only runs of the same word
 *   repeated 3+ times, so legitimate speech like "I I I think..."
 *   (which is rare) is not destroyed.
 */
function normalizeSegment(text: string): string {
  const collapsed = text.trim().replace(/\s+/g, " ");
  if (!collapsed) return "";

  // Drop runs of 3+ identical words: "you you you you" -> "you"
  const deduped = collapsed.replace(
    /\b([\p{L}\p{N}]+)(?:\s+\1){2,}\b/gu,
    "$1"
  );

  return deduped.trim();
}

/**
 * Merge the new Whisper segment into the running buffer.
 *
 * The buffer is the rolling transcript since the last analyzed question.
 * We want to:
 *   - Skip the new segment if it is identical to the buffer's tail
 *     (avoids the "you you you" doubling from overlapping 4s windows).
 *   - Otherwise append, but if the appended tail already ends in
 *     the new segment's start, trim the overlap.
 *   - Cap the buffer at MAX_BUFFER_CHARS to prevent unbounded growth
 *     if a question is never detected.
 */
function mergeTranscript(current: string, incoming: string): string {
  const next = incoming.trim();
  if (!next) return current;

  if (!current.trim()) return next;

  // Exact (whitespace-normalized) duplicate of the buffer.
  if (current.trim().toLowerCase() === next.toLowerCase()) {
    return current;
  }

  const currentLower = current.toLowerCase();
  const nextLower = next.toLowerCase();

  // New segment is already fully contained at the tail of the buffer.
  if (currentLower.endsWith(nextLower)) {
    return current;
  }

  // Find the longest overlap: tail of current == head of next.
  const currentWords = current.split(/\s+/);
  const nextWords = next.split(/\s+/);
  const maxOverlap = Math.min(currentWords.length, nextWords.length);

  let overlap = 0;
  for (let size = maxOverlap; size >= 1; size--) {
    const tail = currentWords
      .slice(-size)
      .join(" ")
      .toLowerCase();
    const head = nextWords
      .slice(0, size)
      .join(" ")
      .toLowerCase();
    if (tail === head) {
      overlap = size;
      break;
    }
  }

  const merged =
    overlap > 0
      ? [...currentWords, ...nextWords.slice(overlap)].join(" ")
      : `${current} ${next}`;

  // Hard cap on buffer length.
  const MAX_BUFFER_CHARS = 2000;
  if (merged.length > MAX_BUFFER_CHARS) {
    return merged.slice(merged.length - MAX_BUFFER_CHARS);
  }
  return merged.trim();
}

/**
 * A segment is "garbage" (and should not be appended to the buffer) when
 * it consists entirely of the same short word repeated — the classic
 * Whisper output on a near-silent segment.
 *
 * Single occurrences or pairs are kept; only 3+ identical words are dropped.
 */
function isRepeatedShortWordGarbage(text: string): boolean {
  const words = text
    .trim()
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean);
  if (words.length < 3) return false;

  const first = words[0];
  if (first.length > 5) return false;

  return words.every((w) => w === first);
}

export function useCopilot() {
  const [status, setStatus] = useState<CopilotStatus>("idle");
  const [transcript, setTranscript] = useState("");
  const [whisperLanguage, setWhisperLanguage] = useState<string | null>(null);
  const [answer, setAnswer] = useState<InterviewAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);

  // All mutable state lives in refs so the capture loop is not re-bound
  // on every React re-render. This is essential for the continuous loop
  // to keep running stably across state updates.
  const runningRef = useRef(false);
  const bufferRef = useRef("");
  const languageRef = useRef<string | null>(null);
  const analyzingRef = useRef(false);
  // Bumped every time the user starts a new session. The loop captures
  // its value at start; an in-flight analyze whose session id no longer
  // matches is discarded, so a stop+start race can never surface a
  // stale answer.
  const sessionRef = useRef(0);

  // Cancel signal passed to recordSegment so an in-progress recording
  // short-circuits cleanly on stop / unmount.
  const cancelRecordRef = useRef({ cancelled: false });

  const clearBuffer = useCallback(() => {
    bufferRef.current = "";
    setTranscript("");
  }, []);

  const stop = useCallback(() => {
    runningRef.current = false;
    cancelRecordRef.current.cancelled = true;
    analyzingRef.current = false;
    clearBuffer();
    setStatus("idle");
  }, [clearBuffer]);

  // Clean up if the component unmounts mid-session.
  useEffect(() => {
    return () => {
      runningRef.current = false;
      cancelRecordRef.current.cancelled = true;
    };
  }, []);

  const loop = useCallback(
    async (stream: MediaStream, mode: AnswerMode, sessionId: number) => {
      while (runningRef.current && sessionRef.current === sessionId) {
        // Reset the cancel flag for each new recording — the previous
        // segment's recording may have flipped it during teardown.
        cancelRecordRef.current = { cancelled: false };
        const blob = await recordSegment(stream, SEGMENT_MS, cancelRecordRef.current);

        if (!runningRef.current || sessionRef.current !== sessionId) {
          break;
        }
        if (!blob) {
          continue;
        }

        let result: { transcript: string; whisper_language: string };
        try {
          result = await transcribeAudio(blob);
        } catch (err) {
          // Real transcription failure (502, network). Show it but keep
          // the loop alive — a single bad segment shouldn't kill the
          // whole session.
          if (runningRef.current && sessionRef.current === sessionId) {
            const msg =
              err instanceof ApiError
                ? err.message
                : "Transcription request failed.";
            setError(msg);
          }
          continue;
        }

        if (!runningRef.current || sessionRef.current !== sessionId) {
          break;
        }

        // Silent / no-speech segment: normal, not an error.
        const rawSegment = (result.transcript || "").trim();
        if (!rawSegment) {
          continue;
        }

        const segmentText = normalizeSegment(rawSegment);
        if (!segmentText) {
          continue;
        }

        // Drop pure-noise segments (3+ identical short words) instead
        // of polluting the buffer.
        if (
          isRepeatedShortWordGarbage(segmentText) &&
          bufferRef.current.trim() === ""
        ) {
          continue;
        }

        const merged = mergeTranscript(bufferRef.current, segmentText);
        bufferRef.current = merged;

        if (result.whisper_language) {
          languageRef.current = result.whisper_language;
          setWhisperLanguage(result.whisper_language);
        }

        setTranscript(merged);

        const { verdict } = detectQuestion(merged);

        if (verdict === "transition") {
          // Interviewer moved on — drop the buffer, do not analyze.
          clearBuffer();
          continue;
        }

        if (verdict !== "question") {
          continue;
        }

        // Ready to analyze. Lock to prevent two analyze calls from
        // running concurrently for the same session, which is the root
        // cause of the "same question answered twice" symptom.
        if (analyzingRef.current) {
          continue;
        }
        analyzingRef.current = true;

        const questionText = bufferRef.current;
        const questionLanguage = languageRef.current;

        // Clear the buffer IMMEDIATELY (synchronously) so the next
        // segment starts a fresh accumulation. If a new segment lands
        // while /analyze is in flight, it builds a new question rather
        // than re-sending the same text.
        clearBuffer();

        setStatus("processing");
        try {
          const resultAnswer = await analyzeQuestion({
            transcript: questionText,
            mode,
            whisperLanguage: questionLanguage,
          });

          // Discard if the session was stopped or restarted.
          if (runningRef.current && sessionRef.current === sessionId) {
            setAnswer(resultAnswer);
            setError(null);
          }
        } catch (err) {
          if (runningRef.current && sessionRef.current === sessionId) {
            const msg =
              err instanceof ApiError
                ? err.message
                : "Analysis failed unexpectedly.";
            setError(msg);
          }
        } finally {
          analyzingRef.current = false;
          if (runningRef.current && sessionRef.current === sessionId) {
            setStatus("listening");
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

      // Bump the session id so any in-flight analyze from a previous
      // session is invalidated.
      sessionRef.current += 1;
      const mySession = sessionRef.current;

      runningRef.current = true;
      analyzingRef.current = false;
      setStatus("listening");

      void loop(stream, mode, mySession);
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
