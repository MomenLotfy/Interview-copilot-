import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Interview Copilot — DevOps / DevSecOps / SRE",
  description: "Local AI coach for Junior DevOps, DevSecOps, and SRE interviews.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-base text-ink font-sans antialiased">{children}</body>
    </html>
  );
}
