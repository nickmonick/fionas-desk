import type { Metadata } from "next";
import { Fira_Sans } from "next/font/google";
import { GeistMono } from "geist/font/mono";
import { Shell } from "@/components/shell";
import "./globals.css";

const sans = Fira_Sans({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-sans" });

export const metadata: Metadata = { title: "Fiona's Desk" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-GB" className={`${sans.variable} ${GeistMono.variable}`}>
      <body className="min-h-screen bg-bg font-sans text-ink antialiased">
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
