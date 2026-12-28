import type { Metadata } from "next";
import Link from "next/link";
import { SiteHeader } from "@/components/SiteHeader";
import "./globals.css";

export const metadata: Metadata = {
  title: "TeachBack — Learn by teaching",
  description:
    "Teach a curious AI beginner, explore the evidence, and check what your partner learned.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <SiteHeader />
        <main id="main-content" className="site-main">
          {children}
        </main>
        <footer className="site-footer">
          <span>TeachBack · Learning by teaching</span>
          <Link href="/settings/accessibility">Accessibility settings</Link>
        </footer>
      </body>
    </html>
  );
}
