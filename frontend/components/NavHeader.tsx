"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { BackendStatus } from "./BackendStatus";

const TABS = [
  { href: "/", label: "analyze" },
  { href: "/evaluate", label: "training" },
  { href: "/copilot", label: "copilot" },
];

export function NavHeader() {
  const pathname = usePathname();

  return (
    <header className="border-b border-border">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
        <div className="flex items-baseline gap-1 font-mono text-sm">
          <span className="text-ink-faint">$</span>
          <span className="text-ink">interview-copilot</span>
          <span className="prompt-caret text-cyan">▌</span>
        </div>

        <nav className="flex items-center gap-1 rounded-full border border-border bg-panel p-1">
          {TABS.map((tab) => {
            const active = pathname === tab.href;
            return (
              <Link
                key={tab.href}
                href={tab.href}
                className={`rounded-full px-3 py-1 font-mono text-xs transition-colors ${
                  active ? "bg-panel-raised text-ink" : "text-ink-muted hover:text-ink"
                }`}
              >
                --{tab.label}
              </Link>
            );
          })}
        </nav>

        <BackendStatus />
      </div>
    </header>
  );
}
