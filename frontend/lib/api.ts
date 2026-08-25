import type { AnswerMode, ApiErrorBody, EvaluationResult, InterviewAnswer, Language } from "./types";

/**
 * Public, browser-facing backend URL.
 *
 * Configure at build time via `NEXT_PUBLIC_API_BASE_URL`. Replit sets
 * this to the deployed backend's public URL (e.g.
 * `https://<repl-name>.<user>.repl.co`); local dev defaults to
 * `http://localhost:8000`.
 *
 * In the browser, `NEXT_PUBLIC_*` is inlined at build time, so changing
 * this requires a rebuild. On Replit, the build is triggered by the
 * deployment step.
 */
export const API_BASE_URL: string =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

/**
 * `true` when API requests should be sent to a relative URL (same-origin
 * as the page). Used by the static-export deployment topology.
 */
export const API_BASE_URL_IS_RELATIVE = API_BASE_URL === "";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function extractErrorMessage(body: ApiErrorBody | undefined, fallback: string): string {
  if (!body || !body.detail) return fallback;
  if (typeof body.detail === "string") return body.detail;
  // FastAPI 422 validation errors come back as a list of {msg, loc}.
  return body.detail.map((e) => e.msg).join("; ") || fallback;
}

async function postJson<T>(path: string, payload: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new ApiError(
      API_BASE_URL_IS_RELATIVE
        ? "Can't reach the backend at /api on this host."
        : "Can't reach the backend. Is it running at " + API_BASE_URL + "?",
      0,
    );
  }

  let body: unknown = undefined;
  try {
    body = await response.json();
  } catch {
    // Non-JSON response body — fall through with body undefined.
  }

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(body as ApiErrorBody, `Request failed with status ${response.status}`),
      response.status
    );
  }

  return body as T;
}

export function analyzeQuestion(params: {
  transcript: string;
  mode: AnswerMode;
  whisperLanguage?: string | null;
}): Promise<InterviewAnswer> {
  return postJson<InterviewAnswer>("/api/interview/analyze", {
    transcript: params.transcript,
    mode: params.mode,
    whisper_language: params.whisperLanguage ?? null,
  });
}

export function evaluateAnswer(params: {
  question: string;
  referenceAnswer: string;
  userAnswer: string;
  language: Language;
}): Promise<EvaluationResult> {
  return postJson<EvaluationResult>("/api/interview/evaluate", {
    question: params.question,
    reference_answer: params.referenceAnswer,
    user_answer: params.userAnswer,
    language: params.language,
  });
}

export interface TranscribeResult {
  transcript: string;
  whisper_language: string;
}

export async function transcribeAudio(audioBlob: Blob): Promise<TranscribeResult> {
  const formData = new FormData();
  // faster-whisper reads by content, but a real extension helps some browsers/servers
  // pick the right container; MediaRecorder on most browsers produces webm/opus.
  formData.append("audio", audioBlob, "recording.webm");

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/interview/transcribe`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new ApiError(
      API_BASE_URL_IS_RELATIVE
        ? "Can't reach the backend at /api on this host."
        : "Can't reach the backend. Is it running at " + API_BASE_URL + "?",
      0,
    );
  }

  let body: unknown = undefined;
  try {
    body = await response.json();
  } catch {
    // fall through with body undefined
  }

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(body as ApiErrorBody, `Transcription failed with status ${response.status}`),
      response.status
    );
  }

  return body as TranscribeResult;
}
