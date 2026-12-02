import React from "react";
import Image from "next/image";
import Link from "next/link";
import { CONDITION_LABELS, formatPriceCents, type Listing } from "@/lib/types";

interface ListingCardProps {
  listing: Listing;
  priority?: boolean;
}

export function ListingCard({ listing, priority = false }: ListingCardProps) {
  const condLabel = CONDITION_LABELS[listing.condition]?.label ?? "Good";

  return (
    <Link
      href={`/listings/${listing.id}`}
      className="group flex flex-col overflow-hidden rounded-card border border-line bg-white transition-shadow duration-150 hover:shadow-[0_2px_12px_rgba(0,0,0,0.07)]"
    >
      <div className="relative aspect-square w-full bg-surface-muted">
        <Image
          src={listing.image_url}
          alt={listing.title}
          fill
          sizes="(max-width: 640px) 50vw, (max-width: 1024px) 25vw, 20vw"
          className="object-cover transition-transform duration-200 group-hover:scale-[1.02]"
          priority={priority}
        />
        <span className="tabular-nums absolute bottom-2 left-2 rounded-control bg-[#222222]/90 px-2 py-0.5 text-[13px] font-bold tracking-tight text-white">
          {formatPriceCents(listing.price_cents)}
        </span>
      </div>

      <div className="flex flex-1 flex-col justify-between p-2.5">
        <h2 className="line-clamp-2 min-h-[36px] text-[13px] font-medium leading-[1.35] text-ink-primary group-hover:text-ink-strong">
          {listing.title}
        </h2>

        <div className="mt-1.5 flex items-center justify-between gap-2 text-[11px] text-ink-secondary">
          <span className="truncate">
            {condLabel}
            {listing.brand && listing.brand.toLowerCase() !== "unknown" ? ` · ${listing.brand}` : ""}
          </span>
          {listing.shipping_paid_by_seller && (
            <span className="shrink-0 rounded-[3px] bg-[#E8F7FE] px-1.5 py-0.5 text-[10px] font-semibold text-[#0B6A94]">
              Free ship
            </span>
          )}
        </div>
      </div>
    </Link>
  );
}

export function ListingCardSkeleton() {
  return (
    <div className="overflow-hidden rounded-card border border-line bg-white" aria-hidden="true">
      <div className="aspect-square w-full animate-pulse bg-surface-muted" />
      <div className="space-y-2 p-2.5">
        <div className="h-3.5 w-11/12 animate-pulse rounded bg-surface-muted" />
        <div className="h-3.5 w-2/3 animate-pulse rounded bg-surface-muted" />
        <div className="h-3 w-1/2 animate-pulse rounded bg-surface-muted" />
      </div>
    </div>
  );
}
