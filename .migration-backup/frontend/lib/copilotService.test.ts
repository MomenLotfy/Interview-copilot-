import { describe, expect, it } from "vitest";
import { detectQuestion } from "./copilotService";

describe("detectQuestion", () => {
  it("detects a clear English technical question", () => {
    const result = detectQuestion("How would you troubleshoot a Kubernetes pod that keeps restarting?");
    expect(result.verdict).toBe("question");
  });

  it("responds to a question without a trailing question mark once it's long enough", () => {
    const result = detectQuestion("Tell me about a time you handled a production incident");
    expect(result.verdict).toBe("question");
  });

  it("responds to a plain declarative technical statement — not just interrogative phrasing", () => {
    // The system is designed to respond to whatever the interviewer actually
    // says, not just speech matching a question pattern.
    const result = detectQuestion("Kubernetes pods are the smallest deployable unit in the cluster.");
    expect(result.verdict).toBe("question");
  });

  it("responds to an unusually phrased question with no recognizable interrogative marker", () => {
    const result = detectQuestion("Walk me through what happens when a container hits its memory limit.");
    expect(result.verdict).toBe("question");
  });

  it("ignores a non-question transition phrase", () => {
    const result = detectQuestion("Okay, let's move to another topic now");
    expect(result.verdict).toBe("transition");
  });

  it("ignores small talk", () => {
    const result = detectQuestion("Nice to meet you, thanks for joining today");
    expect(result.verdict).toBe("transition");
  });

  it("ignores a short Arabic transition phrase", () => {
    const result = detectQuestion("طيب خلينا ننتقل لموضوع تاني");
    expect(result.verdict).toBe("transition");
  });

  it("detects a clear Arabic question", () => {
    const result = detectQuestion("احكيلي عن موقف اختلفت فيه مع زميلك في قرار تقني");
    expect(result.verdict).toBe("question");
  });

  it("detects an Arabic question ending in the Arabic question mark", () => {
    const result = detectQuestion("هتعمل إيه لو الـ Pod دخل CrashLoopBackOff؟");
    expect(result.verdict).toBe("question");
  });

  it("responds to an Arabic question with unusual phrasing and no marker from any fixed list", () => {
    // No hardcoded Arabic interrogative word here at all — just a sentence-ending
    // mark and enough words. This is exactly the case a fixed keyword list would miss.
    const result = detectQuestion("عايزين نفهم منك تفاصيل أكتر عن الخبرة بتاعتك مع الـ incidents.");
    expect(result.verdict).toBe("question");
  });

  it("detects a mixed Arabic/English technical question", () => {
    const result = detectQuestion("إزاي هتعمل troubleshoot لـ Kubernetes pod بيعمل restart كل شوية؟");
    expect(result.verdict).toBe("question");
  });

  it("keeps buffering a very short, low-content fragment", () => {
    const result = detectQuestion("okay yes");
    expect(result.verdict).toBe("pending");
  });

  it("keeps buffering an empty buffer", () => {
    const result = detectQuestion("   ");
    expect(result.verdict).toBe("pending");
  });

  it("keeps buffering a short fragment with no sentence-ending mark yet", () => {
    const result = detectQuestion("so basically what");
    expect(result.verdict).toBe("pending");
  });

  it("becomes ready once a short fragment crosses the word threshold even without punctuation", () => {
    const result = detectQuestion("so basically what happens is the pod restarts constantly and");
    expect(result.verdict).toBe("question");
  });

  it("forces a decision once the hard buffer cap is reached", () => {
    const longRamble = Array(90).fill("word").join(" ");
    const result = detectQuestion(longRamble);
    expect(result.verdict).toBe("question");
  });
});
