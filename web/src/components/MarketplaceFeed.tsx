"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { fetchListings } from "@/lib/api";
import type { Listing } from "@/lib/types";
import { ListingCard, ListingCardSkeleton } from "./ListingCard";

interface MarketplaceFeedProps {
  initialItems: Listing[];
  initialCursor: string | null;
  initialError?: string | null;
}

export function MarketplaceFeed({
  initialItems,
  initialCursor,
  initialError = null,
}: MarketplaceFeedProps) {
  const router = useRouter();
  const searchParams = useSearchParams();

  const q = searchParams.get("q") || "";
  const category = searchParams.get("category") || "all";
  const minParam = searchParams.get("min") || "";
  const maxParam = searchParams.get("max") || "";

  const [items, setItems] = useState<Listing[]>(initialItems);
  const [nextCursor, setNextCursor] = useState<string | null>(initialCursor);
  const [loading, setLoading] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [wakingUp, setWakingUp] = useState(false);
  const [error, setError] = useState<string | null>(initialError);

  const [minInput, setMinInput] = useState(minParam);
  const [maxInput, setMaxInput] = useState(maxParam);

  useEffect(() => {
    setMinInput(minParam);
    setMaxInput(maxParam);
  }, [minParam, maxParam]);

  const loadFiltered = useCallback(async () => {
    setLoading(true);
    setError(null);
    setWakingUp(false);
    try {
      const data = await fetchListings(
        { q, category, min: minParam, max: maxParam, limit: 25 },
        () => setWakingUp(true)
      );
      setItems(data.items ?? []);
      setNextCursor(data.next_cursor ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load listings");
    } finally {
      setLoading(false);
      setWakingUp(false);
    }
  }, [q, category, minParam, maxParam]);

  // Re-sync when URL searchParams change client-side
  const queryKey = `${q}|${category}|${minParam}|${maxParam}`;
  const [lastSyncedKey, setLastSyncedKey] = useState(queryKey);
  useEffect(() => {
    if (queryKey !== lastSyncedKey) {
      setLastSyncedKey(queryKey);
      void loadFiltered();
    }
  }, [queryKey, lastSyncedKey, loadFiltered]);

  async function handleLoadMore() {
    if (!nextCursor || loadingMore) return;
    setLoadingMore(true);
    setWakingUp(false);
    try {
      const data = await fetchListings(
        { q, category, min: minParam, max: maxParam, cursor: nextCursor, limit: 25 },
        () => setWakingUp(true)
      );
      setItems((prev) => [...prev, ...(data.items ?? [])]);
      setNextCursor(data.next_cursor ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load more listings");
    } finally {
      setLoadingMore(false);
      setWakingUp(false);
    }
  }

  function applyPriceFilter(e: React.FormEvent) {
    e.preventDefault();
    const params = new URLSearchParams(searchParams.toString());
    if (minInput.trim()) params.set("min", minInput.trim());
    else params.delete("min");
    if (maxInput.trim()) params.set("max", maxInput.trim());
    else params.delete("max");
    const qs = params.toString();
    router.push(qs ? `/?${qs}` : "/");
  }

  function resetAllFilters() {
    setMinInput("");
    setMaxInput("");
    router.push("/");
  }

  const hasFilters = Boolean(q || (category && category !== "all") || minParam || maxParam);

  return (
    <div className="mx-auto max-w-7xl px-3 py-4 sm:px-6 sm:py-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
        <div className="flex items-baseline gap-2.5">
          <h1 className="text-[18px] font-bold tracking-tight text-ink-strong">
            {q ? `Results for "${q}"` : "Fresh marketplace listings"}
          </h1>
          <span className="tabular-nums text-[12px] text-ink-secondary">
            {loading ? "Updating..." : `${items.length} shown`}
          </span>
        </div>

        <form onSubmit={applyPriceFilter} className="flex flex-wrap items-center gap-2">
          <label htmlFor="filter-min" className="text-[12px] font-medium text-ink-secondary">
            Price
          </label>
          <input
            id="filter-min"
            type="number"
            min="0"
            step="1"
            inputMode="numeric"
            placeholder="Min $"
            value={minInput}
            onChange={(e) => setMinInput(e.target.value)}
            className="tabular-nums h-8 w-20 rounded-control border border-line bg-white px-2 text-[12px] text-ink-strong placeholder:text-ink-secondary focus:border-ink-strong focus:outline-none"
          />
          <span className="text-[12px] text-ink-secondary" aria-hidden="true">
            –
          </span>
          <label htmlFor="filter-max" className="sr-only">
            Maximum price in dollars
          </label>
          <input
            id="filter-max"
            type="number"
            min="0"
            step="1"
            inputMode="numeric"
            placeholder="Max $"
            value={maxInput}
            onChange={(e) => setMaxInput(e.target.value)}
            className="tabular-nums h-8 w-20 rounded-control border border-line bg-white px-2 text-[12px] text-ink-strong placeholder:text-ink-secondary focus:border-ink-strong focus:outline-none"
          />
          <button
            type="submit"
            className="h-8 rounded-control border border-line bg-surface-muted px-3 text-[12px] font-semibold text-ink-strong hover:bg-surface-hover"
          >
            Apply
          </button>
          {hasFilters && (
            <button
              type="button"
              onClick={resetAllFilters}
              className="h-8 rounded-control px-2.5 text-[12px] font-medium text-ink-secondary underline-offset-2 hover:text-ink-strong hover:underline"
            >
              Clear
            </button>
          )}
        </form>
      </div>

      {wakingUp && (
        <div
          role="status"
          className="mb-4 rounded-control border border-[#B8E6FA] bg-[#F2FAFE] px-3.5 py-2.5 text-[13px] text-[#0B5D80]"
        >
          Waking up the server (free tier)... This first request may take a few seconds.
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-card border border-[#FFD1D4] bg-[#FFF5F5] px-4 py-3 text-[13px] text-[#B41822]"
        >
          <span>{error}</span>
          <button
            type="button"
            onClick={() => void loadFiltered()}
            className="rounded-control border border-[#F5A8AE] bg-white px-3 py-1 text-[12px] font-semibold text-[#B41822] hover:bg-[#FFF0F1]"
          >
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 lg:gap-3.5">
          {Array.from({ length: 15 }).map((_, idx) => (
            <ListingCardSkeleton key={idx} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-card border border-line bg-surface-muted px-6 py-14 text-center">
          <p className="text-[15px] font-semibold text-ink-strong">No listings match these filters</p>
          <p className="mt-1 max-w-md text-[13px] text-ink-secondary">
            Try clearing your price bounds or searching a broader product or brand keyword.
          </p>
          {hasFilters && (
            <button
              type="button"
              onClick={resetAllFilters}
              className="mt-4 rounded-control bg-ink-strong px-4 py-2 text-[13px] font-semibold text-white hover:opacity-90"
            >
              Reset filters
            </button>
          )}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 lg:gap-3.5">
            {items.map((item, idx) => (
              <ListingCard key={item.id} listing={item} priority={idx < 2} />
            ))}
          </div>

          {nextCursor && (
            <div className="mt-7 flex justify-center">
              <button
                type="button"
                onClick={handleLoadMore}
                disabled={loadingMore}
                className="h-10 rounded-control border border-ink-strong bg-white px-6 text-[13px] font-semibold text-ink-strong transition-colors hover:bg-surface-muted disabled:opacity-50"
              >
                {loadingMore ? "Loading..." : "Load more items"}
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
