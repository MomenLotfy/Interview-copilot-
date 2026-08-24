import { NavHeader } from "@/components/NavHeader";
import { CopilotConsole } from "@/components/copilot/CopilotConsole";

export default function CopilotPage() {
  return (
    <main className="min-h-screen">
      <NavHeader />

      <div className="mx-auto max-w-5xl px-6 py-10">
        <div className="mb-6">
          <h1 className="text-lg font-medium text-ink">Copilot mode</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Listens continuously — from your microphone or a shared tab/system audio — and surfaces a
            coached answer as soon as it detects a complete interview question. Filler and transition talk
            ("let's move on to...") is ignored automatically.
          </p>
        </div>

        <CopilotConsole />
      </div>
    </main>
  );
}
