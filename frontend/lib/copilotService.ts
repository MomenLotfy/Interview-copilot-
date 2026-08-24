/**
 * Copilot speech-readiness detection.
 *
 * Deliberately NOT an LLM call per transcript chunk — that would be slow and
 * expensive for something that runs continuously while listening. Instead,
 * a cheap, deterministic heuristic decides whether the accumulated transcript
 * buffer is ready to send to /analyze, looks like the interviewer moving on
 * (discard, don't analyze), or is still incomplete (keep listening).
 *
 * Design intent: respond to whatever the interviewer actually says, not just
 * speech that matches a specific question pattern. Real interviewers phrase
 * questions in more ways than any keyword list can enumerate — especially in
 * Arabic, which has far more ways to ask something than a fixed marker list
 * can capture. So the only thing actively filtered out is recognizable
 * transition/filler talk ("let's move on to...") and fragments too short to
 * contain anything analyzable — everything else gets a real answer.
 *
 * This mirrors the backend's philosophy for requires_star (app/services/star_rules.py):
 * a cheap deterministic rule first, LLM only for what actually needs judgment —
 * here, the LLM classification happens inside /analyze itself, only once the
 * buffer has already been judged ready to send.
 */

export type BufferVerdict = "question" | "transition" | "pending";

export interface DetectionResult {
  verdict: BufferVerdict;
  reason: string;
}

const SENTENCE_END_MARKS = [".", "!", "?", "؟", "۔"];

// Signals the interviewer is transitioning, not asking or saying anything
// worth analyzing — these short-circuit to "transition" even if the buffer
// is otherwise non-empty, so a stale buffer never bleeds into whatever's
// said next, and the copilot never tries to "answer" small talk.
const TRANSITION_PHRASES = [
  "let's move to",
  "let's move on",
  "moving on",
  "next question",
  "let's talk about something else",
  "okay let's",
  "alright let's",
  "great, next",
  "thank you, let's",
  "that's all for",
  "thanks for your time",
  "nice to meet you",
  "how are you",
  "خلينا ننتقل",
  "نروح لموضوع",
  "السؤال الجاي",
  "طيب خلينا",
  "تمام خلينا",
  "خلاص خلينا",
  "تشرفنا",
  "إزيك",
  "ازيك",
  "أهلا وسهلا",
  "اهلا وسهلا",
];

// Below this many words, a fragment almost never carries enough content to
// answer meaningfully ("okay", "mm-hmm", "right") — keep accumulating.
const MIN_WORDS_TO_HOLD = 3;

// Once the buffer reaches this many words, treat it as ready even without a
// sentence-ending mark — long enough that it's very unlikely to be a
// meaningless fragment, and waiting longer just adds latency.
const READY_WORD_THRESHOLD = 8;

// Hard safety cap: if the buffer somehow grows past this without ever
// resolving (e.g. sentence-end detection missed something unusual), force a
// decision rather than growing unboundedly.
const MAX_BUFFER_WORDS = 80;

function wordCount(text: string): number {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

function containsAny(haystack: string, needles: string[]): boolean {
  const lower = haystack.toLowerCase();
  return needles.some((needle) => lower.includes(needle.toLowerCase()));
}

export function detectQuestion(buffer: string): DetectionResult {
  const trimmed = buffer.trim();

  if (!trimmed) {
    return { verdict: "pending", reason: "empty buffer" };
  }

  if (containsAny(trimmed, TRANSITION_PHRASES)) {
    return { verdict: "transition", reason: "transition/small-talk phrase detected — not worth analyzing" };
  }

  const words = wordCount(trimmed);

  if (words < MIN_WORDS_TO_HOLD) {
    return { verdict: "pending", reason: "too short to contain analyzable content yet" };
  }

  const endsWithSentenceMark = SENTENCE_END_MARKS.some((mark) => trimmed.endsWith(mark));

  if (endsWithSentenceMark || words >= READY_WORD_THRESHOLD) {
    return { verdict: "question", reason: "enough content to respond to" };
  }

  if (words >= MAX_BUFFER_WORDS) {
    return { verdict: "question", reason: "buffer cap reached — responding to what's accumulated" };
  }

  return { verdict: "pending", reason: "still accumulating — likely mid-sentence" };
}
