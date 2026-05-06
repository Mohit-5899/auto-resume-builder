import type { Metadata } from "next";
import { Instrument_Serif, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const serif = Instrument_Serif({
  subsets: ["latin"],
  weight: "400",
  style: ["normal", "italic"],
  variable: "--font-instrument",
  display: "swap",
});

const mono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-jetbrains",
  display: "swap",
});

export const metadata: Metadata = {
  title: "career-autopilot · your career, on autopilot",
  description:
    "Local-first agent that watches your code, drafts weekly resume bullets via LLM with anti-hallucination guardrails, confirms via Telegram, and produces JD-tailored LaTeX PDFs with ATS scoring. MIT, runs on your laptop.",
  keywords: [
    "resume",
    "AI",
    "LLM",
    "Claude",
    "automation",
    "developer tools",
    "ATS",
    "open source",
  ],
  authors: [{ name: "Mohit Mandawat", url: "https://github.com/Mohit-5899" }],
  openGraph: {
    title: "career-autopilot",
    description: "Your career, on autopilot. Local-first.",
    url: "https://career-autopilot.vercel.app",
    siteName: "career-autopilot",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "career-autopilot",
    description: "Your career, on autopilot.",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${serif.variable} ${mono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
