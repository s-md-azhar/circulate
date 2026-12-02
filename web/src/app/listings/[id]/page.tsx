import React from "react";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ChevronLeftIcon, SparkleIcon, TruckIcon } from "@/components/Icons";
import { ListingCard } from "@/components/ListingCard";
import { fetchListingDetail } from "@/lib/api";
import { CONDITION_LABELS, formatPriceCents } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function ListingDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const detail = await fetchListingDetail(id);
  if (!detail) {
    notFound();
  }

  const conditionInfo = CONDITION_LABELS[detail.condition] ?? {
    label: "Good",
    hint: "Gently used",
  };
  const listedDate = new Date(detail.created_at).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

  const deltaPercent =
    detail.suggested_price_cents && detail.suggested_price_cents > 0
      ? Math.round(
          ((detail.price_cents - detail.suggested_price_cents) /
            detail.suggested_price_cents) *
            100
        )
      : null;

  return (
    <div className="mx-auto max-w-6xl px-3 py-5 sm:px-6">
      <nav aria-label="Breadcrumb" className="mb-4 flex items-center gap-1.5 text-[12px] text-ink-secondary">
        <Link href="/" className="inline-flex items-center gap-1 hover:text-ink-strong">
          <ChevronLeftIcon className="h-3.5 w-3.5" />
          <span>Back to listings</span>
        </Link>
        <span aria-hidden="true">/</span>
        <Link
          href={`/?category=${detail.category_slug}`}
          className="hover:text-ink-strong hover:underline"
        >
          {detail.category_name}
        </Link>
      </nav>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-12 md:gap-8">
        <div className="md:col-span-6">
          <div className="relative aspect-square w-full overflow-hidden rounded-card border border-line bg-surface-muted">
            <Image
              src={detail.image_url}
              alt={detail.title}
              fill
              sizes="(max-width: 768px) 100vw, 50vw"
              className="object-cover"
              priority
            />
          </div>
        </div>

        <div className="flex flex-col md:col-span-6">
          <div className="flex flex-wrap items-center gap-2 text-[12px] text-ink-secondary">
            <span className="rounded-control border border-line bg-surface-muted px-2 py-0.5 font-medium text-ink-primary">
              {detail.category_name}
            </span>
            {detail.brand && detail.brand.toLowerCase() !== "unknown" && (
              <span className="font-medium text-ink-strong">{detail.brand}</span>
            )}
            <span>·</span>
            <span>Listed {listedDate}</span>
          </div>

          <h1 className="mt-2 text-[22px] font-bold leading-snug tracking-tight text-ink-strong">
            {detail.title}
          </h1>

          <div className="mt-3 flex flex-wrap items-baseline gap-3">
            <span className="tabular-nums text-[28px] font-bold tracking-tight text-ink-strong">
              {formatPriceCents(detail.price_cents)}
            </span>
            {detail.shipping_paid_by_seller ? (
              <span className="inline-flex items-center gap-1 rounded-control bg-[#E8F7FE] px-2 py-1 text-[12px] font-semibold text-[#0B6A94]">
                <TruckIcon className="h-3.5 w-3.5" />
                Free shipping (seller pays)
              </span>
            ) : (
              <span className="rounded-control border border-line bg-surface-muted px-2 py-1 text-[12px] text-ink-secondary">
                Buyer pays shipping
              </span>
            )}
          </div>

          {detail.suggested_price_cents && (
            <div className="mt-4 flex items-start gap-2.5 rounded-card border border-line bg-surface-muted p-3">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-blue/20 text-[#0B6A94]">
                <SparkleIcon className="h-3.5 w-3.5" />
              </span>
              <div className="text-[13px]">
                <div className="font-semibold text-ink-strong">
                  ML market estimate:{" "}
                  <span className="tabular-nums">
                    {formatPriceCents(detail.suggested_price_cents)}
                  </span>
                </div>
                <p className="mt-0.5 text-[12px] text-ink-secondary">
                  {deltaPercent === null || Math.abs(deltaPercent) <= 5
                    ? "Priced right around recent Mercari market comps."
                    : deltaPercent < 0
                    ? `Priced ${Math.abs(deltaPercent)}% below the model estimate.`
                    : `Priced ${deltaPercent}% above the model estimate.`}
                </p>
              </div>
            </div>
          )}

          <dl className="mt-5 divide-y divide-line rounded-card border border-line bg-white text-[13px]">
            <div className="flex items-center justify-between px-3.5 py-2.5">
              <dt className="text-ink-secondary">Condition</dt>
              <dd className="font-medium text-ink-strong">
                {conditionInfo.label}{" "}
                <span className="font-normal text-ink-secondary">
                  — {conditionInfo.hint}
                </span>
              </dd>
            </div>
            <div className="flex items-center justify-between px-3.5 py-2.5">
              <dt className="text-ink-secondary">Brand</dt>
              <dd className="font-medium text-ink-strong">
                {detail.brand || "Unknown"}
              </dd>
            </div>
            <div className="flex items-center justify-between px-3.5 py-2.5">
              <dt className="text-ink-secondary">Category</dt>
              <dd className="font-medium text-ink-strong">{detail.category_name}</dd>
            </div>
            <div className="flex items-center justify-between px-3.5 py-2.5">
              <dt className="text-ink-secondary">Shipping</dt>
              <dd className="font-medium text-ink-strong">
                {detail.shipping_paid_by_seller ? "Included (Seller paid)" : "Buyer paid"}
              </dd>
            </div>
          </dl>

          <section className="mt-5" aria-labelledby="desc-heading">
            <h2 id="desc-heading" className="text-[13px] font-semibold uppercase tracking-wide text-ink-secondary">
              Description
            </h2>
            <p className="mt-1.5 whitespace-pre-line text-[14px] leading-relaxed text-ink-primary">
              {detail.description || "No seller description provided."}
            </p>
          </section>

          <div className="mt-6 flex flex-wrap gap-3 border-t border-line pt-5">
            <Link
              href={`/sell?category=${detail.category_id}`}
              className="inline-flex h-10 flex-1 items-center justify-center rounded-control bg-brand-cta px-5 text-[14px] font-semibold text-white transition-colors hover:bg-brand-cta-hover"
            >
              Sell a similar item
            </Link>
            <Link
              href={`/?category=${detail.category_slug}`}
              className="inline-flex h-10 items-center justify-center rounded-control border border-ink-strong bg-white px-5 text-[14px] font-semibold text-ink-strong hover:bg-surface-muted"
            >
              Browse {detail.category_name}
            </Link>
          </div>
        </div>
      </div>

      {detail.similar && detail.similar.length > 0 && (
        <section className="mt-10 border-t border-line pt-6" aria-labelledby="similar-heading">
          <div className="mb-3.5 flex items-center justify-between">
            <h2 id="similar-heading" className="text-[16px] font-bold text-ink-strong">
              Similar items in {detail.category_name}
            </h2>
            <Link
              href={`/?category=${detail.category_slug}`}
              className="text-[13px] font-medium text-ink-secondary hover:text-ink-strong hover:underline"
            >
              View all
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 lg:gap-3.5">
            {detail.similar.map((item) => (
              <ListingCard key={item.id} listing={item} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
