"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { DEFAULT_CATEGORIES, type Category } from "@/lib/types";
import { CloseIcon, SearchIcon, TagIcon } from "./Icons";

interface HeaderProps {
  categories?: Category[];
}

export function Header({ categories = DEFAULT_CATEGORIES }: HeaderProps) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const currentQuery = searchParams.get("q") || "";
  const currentCategory = searchParams.get("category") || "all";
  const [queryInput, setQueryInput] = useState(currentQuery);

  useEffect(() => {
    setQueryInput(currentQuery);
  }, [currentQuery]);

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    const params = new URLSearchParams(pathname === "/" ? searchParams.toString() : "");
    const trimmed = queryInput.trim();
    if (trimmed) {
      params.set("q", trimmed);
    } else {
      params.delete("q");
    }
    const qs = params.toString();
    router.push(qs ? `/?${qs}` : "/");
  }

  function handleCategoryClick(slug: string) {
    const params = new URLSearchParams(pathname === "/" ? searchParams.toString() : "");
    if (slug === "all") {
      params.delete("category");
    } else {
      params.set("category", slug);
    }
    const qs = params.toString();
    router.push(qs ? `/?${qs}` : "/");
  }

  function clearSearch() {
    setQueryInput("");
    const params = new URLSearchParams(pathname === "/" ? searchParams.toString() : "");
    params.delete("q");
    const qs = params.toString();
    router.push(qs ? `/?${qs}` : "/");
  }

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-surface-page">
      <div className="mx-auto flex max-w-7xl items-center gap-3 px-3 py-2.5 sm:gap-5 sm:px-6">
        <Link
          href="/"
          className="flex shrink-0 items-center gap-2 rounded-control py-1 focus-visible:outline-2"
          aria-label="Circulate home"
        >
          <span
            className="flex h-7 w-7 items-center justify-center rounded-[6px] bg-brand-red text-white"
            aria-hidden="true"
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={2.75}>
              <path d="M16.5 8.5a6 6 0 1 0 0 7" strokeLinecap="round" />
            </svg>
          </span>
          <span className="text-[19px] font-bold tracking-tight text-ink-strong">
            circulate
          </span>
        </Link>

        <search className="min-w-0 flex-1">
          <form onSubmit={handleSearchSubmit} className="relative flex items-center">
            <label htmlFor="global-search" className="sr-only">
              Search listings
            </label>
            <SearchIcon className="pointer-events-none absolute left-3 h-4 w-4 text-ink-secondary" />
            <input
              id="global-search"
              type="search"
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Search items, brands, models..."
              className="h-9 w-full rounded-control border border-line bg-surface-muted pl-9 pr-16 text-[13px] text-ink-strong placeholder:text-ink-secondary focus:border-ink-strong focus:bg-white focus:outline-none"
            />
            {queryInput && (
              <button
                type="button"
                onClick={clearSearch}
                aria-label="Clear search"
                className="absolute right-11 rounded p-1 text-ink-secondary hover:text-ink-strong"
              >
                <CloseIcon className="h-3.5 w-3.5" />
              </button>
            )}
            <button
              type="submit"
              className="absolute right-1.5 rounded-control px-2.5 py-1 text-[12px] font-semibold text-ink-primary hover:bg-surface-hover"
            >
              Search
            </button>
          </form>
        </search>

        <nav aria-label="Primary navigation" className="flex shrink-0 items-center gap-2 sm:gap-3">
          <Link
            href="/status"
            className={`hidden rounded-control px-2.5 py-1.5 text-[13px] font-medium transition-colors sm:inline-flex ${
              pathname === "/status"
                ? "bg-surface-muted text-ink-strong"
                : "text-ink-secondary hover:bg-surface-muted hover:text-ink-strong"
            }`}
          >
            Status
          </Link>
          <Link
            href="/sell"
            className="inline-flex h-9 items-center gap-1.5 rounded-control bg-brand-cta px-3.5 text-[13px] font-semibold text-white transition-colors hover:bg-brand-cta-hover"
          >
            <TagIcon className="h-3.5 w-3.5" />
            <span>Sell</span>
          </Link>
        </nav>
      </div>

      {pathname === "/" && (
        <div className="border-t border-line bg-surface-page">
          <nav
            aria-label="Categories"
            className="mx-auto flex max-w-7xl items-center gap-1.5 overflow-x-auto px-3 py-2 sm:px-6"
          >
            <button
              type="button"
              onClick={() => handleCategoryClick("all")}
              aria-pressed={currentCategory === "all"}
              className={`shrink-0 rounded-pill border px-3 py-1 text-[12px] font-medium transition-colors ${
                currentCategory === "all"
                  ? "border-ink-strong bg-ink-strong text-white"
                  : "border-line bg-white text-ink-primary hover:border-ink-secondary hover:bg-surface-muted"
              }`}
            >
              All items
            </button>
            {categories.map((cat) => {
              const active = currentCategory === cat.slug || currentCategory === String(cat.id);
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => handleCategoryClick(cat.slug)}
                  aria-pressed={active}
                  className={`shrink-0 rounded-pill border px-3 py-1 text-[12px] font-medium transition-colors ${
                    active
                      ? "border-ink-strong bg-ink-strong text-white"
                      : "border-line bg-white text-ink-primary hover:border-ink-secondary hover:bg-surface-muted"
                  }`}
                >
                  {cat.name}
                </button>
              );
            })}
            <Link
              href="/status"
              className="ml-auto shrink-0 rounded-pill border border-line px-2.5 py-1 text-[12px] font-medium text-ink-secondary hover:text-ink-strong sm:hidden"
            >
              Status
            </Link>
          </nav>
        </div>
      )}
    </header>
  );
}
