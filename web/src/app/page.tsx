import React, { Suspense } from "react";
import { MarketplaceFeed } from "@/components/MarketplaceFeed";
import { ListingCardSkeleton } from "@/components/ListingCard";
import { fetchListings } from "@/lib/api";

export const dynamic = "force-dynamic";

function firstParam(val: string | string[] | undefined): string {
  if (Array.isArray(val)) return val[0] ?? "";
  return val ?? "";
}

export default async function HomePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sp = await searchParams;
  const q = firstParam(sp.q);
  const category = firstParam(sp.category);
  const min = firstParam(sp.min);
  const max = firstParam(sp.max);

  let initialItems = [] as Awaited<ReturnType<typeof fetchListings>>["items"];
  let initialCursor: string | null = null;
  let initialError: string | null = null;

  try {
    const data = await fetchListings({ q, category, min, max, limit: 25 });
    initialItems = data.items ?? [];
    initialCursor = data.next_cursor ?? null;
  } catch (err) {
    initialError = err instanceof Error ? err.message : "Unable to connect to marketplace API";
  }

  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-7xl px-3 py-5 sm:px-6">
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 lg:gap-3.5">
            {Array.from({ length: 15 }).map((_, i) => (
              <ListingCardSkeleton key={i} />
            ))}
          </div>
        </div>
      }
    >
      <MarketplaceFeed
        initialItems={initialItems}
        initialCursor={initialCursor}
        initialError={initialError}
      />
    </Suspense>
  );
}
