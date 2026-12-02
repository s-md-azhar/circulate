import type { Metadata } from "next";
import { Inter } from "next/font/google";
import React, { Suspense } from "react";
import Link from "next/link";
import { Header } from "@/components/Header";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Circulate — Pre-owned Marketplace & Smart Price Suggestions",
  description:
    "Buy and sell pre-owned apparel, electronics, collectibles, and home goods with real-time ML price guidance.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="flex min-h-dvh flex-col bg-surface-page font-sans text-ink-primary">
        <Suspense
          fallback={
            <header className="h-[57px] border-b border-line bg-surface-page" />
          }
        >
          <Header />
        </Suspense>

        <main className="flex-1">{children}</main>

        <footer className="mt-12 border-t border-line bg-surface-muted py-6">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-3 text-[12px] text-ink-on-muted sm:px-6">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-ink-strong">circulate</span>
              <span>·</span>
              <span>Peer-to-peer marketplace with real-time Ridge price inference</span>
            </div>
            <div className="flex items-center gap-4">
              <Link href="/" className="hover:text-ink-strong">
                Browse
              </Link>
              <Link href="/sell" className="hover:text-ink-strong">
                Sell an item
              </Link>
              <Link href="/status" className="hover:text-ink-strong">
                System status
              </Link>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
