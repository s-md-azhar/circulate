"use client";

import React, { Suspense, useEffect, useMemo, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { SparkleIcon } from "@/components/Icons";
import { createListing, suggestPrice } from "@/lib/api";
import {
  CONDITION_LABELS,
  DEFAULT_CATEGORIES,
  formatUSD,
  type SuggestResponse,
} from "@/lib/types";

function SellFormInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialCatId = Number(searchParams.get("category")) || DEFAULT_CATEGORIES[3].id;

  const [title, setTitle] = useState("");
  const [categoryId, setCategoryId] = useState<number>(
    DEFAULT_CATEGORIES.some((c) => c.id === initialCatId) ? initialCatId : 4
  );
  const [brand, setBrand] = useState("");
  const [condition, setCondition] = useState<number>(2);
  const [shippingPaidBySeller, setShippingPaidBySeller] = useState<boolean>(true);
  const [description, setDescription] = useState("");
  const [priceInput, setPriceInput] = useState("");
  const [imageVariant, setImageVariant] = useState<number>(1);

  const [suggestLoading, setSuggestLoading] = useState(false);
  const [suggestion, setSuggestion] = useState<SuggestResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [wakingUp, setWakingUp] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const selectedCategory = useMemo(
    () => DEFAULT_CATEGORIES.find((c) => c.id === categoryId) ?? DEFAULT_CATEGORIES[0],
    [categoryId]
  );

  const imageUrl = `/placeholders/${selectedCategory.slug}-${imageVariant}.png`;
  const abortRef = useRef<AbortController | null>(null);

  // Debounced live ML price suggestion
  useEffect(() => {
    const trimmedTitle = title.trim();
    if (trimmedTitle.length < 2) {
      setSuggestion(null);
      setSuggestLoading(false);
      return;
    }

    const timer = setTimeout(async () => {
      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;
      setSuggestLoading(true);

      try {
        const res = await suggestPrice(
          {
            name: trimmedTitle,
            item_description: description.trim(),
            category_name: selectedCategory.name,
            category_id: selectedCategory.id,
            brand_name: brand.trim() || "unknown",
            item_condition_id: condition,
            shipping: shippingPaidBySeller ? 1 : 0,
          },
          ctrl.signal,
          () => setWakingUp(true)
        );
        if (!ctrl.signal.aborted) {
          setSuggestion(res);
        }
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") return;
        if (!ctrl.signal.aborted) {
          setSuggestion({
            suggested_price: null,
            low: null,
            high: null,
            model_version: null,
            ml_status: "degraded",
          });
        }
      } finally {
        if (!ctrl.signal.aborted) {
          setSuggestLoading(false);
          setWakingUp(false);
        }
      }
    }, 350);

    return () => {
      clearTimeout(timer);
      abortRef.current?.abort();
    };
  }, [title, description, selectedCategory.id, selectedCategory.name, brand, condition, shippingPaidBySeller]);

  function applySuggestedPrice() {
    if (suggestion?.suggested_price) {
      setPriceInput(suggestion.suggested_price.toFixed(2));
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitError(null);

    const parsedPrice = Number(priceInput);
    if (title.trim().length < 2) {
      setSubmitError("Title must be at least 2 characters.");
      return;
    }
    if (!Number.isFinite(parsedPrice) || parsedPrice <= 0) {
      setSubmitError("Enter a valid asking price greater than $0.");
      return;
    }

    setSubmitting(true);
    setWakingUp(false);
    try {
      const created = await createListing(
        {
          title: title.trim(),
          description: description.trim(),
          price_cents: Math.round(parsedPrice * 100),
          condition,
          brand: brand.trim() || "unknown",
          category_id: selectedCategory.id,
          shipping_paid_by_seller: shippingPaidBySeller,
          image_url: imageUrl,
        },
        () => setWakingUp(true)
      );
      router.push(`/listings/${created.id}`);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Could not publish listing");
      setSubmitting(false);
      setWakingUp(false);
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-3 py-6 sm:px-6">
      <div className="mb-5 flex items-baseline justify-between border-b border-line pb-3">
        <div>
          <h1 className="text-[20px] font-bold tracking-tight text-ink-strong">
            List an item
          </h1>
          <p className="mt-0.5 text-[13px] text-ink-secondary">
            Real-time price guidance updates automatically as you fill in item details.
          </p>
        </div>
        <Link href="/" className="text-[13px] font-medium text-ink-secondary hover:text-ink-strong">
          Cancel
        </Link>
      </div>

      {wakingUp && (
        <div
          role="status"
          className="mb-4 rounded-control border border-[#B8E6FA] bg-[#F2FAFE] px-3.5 py-2.5 text-[13px] text-[#0B5D80]"
        >
          Waking up the server (free tier)... Your request is in progress.
        </div>
      )}

      {submitError && (
        <div
          role="alert"
          className="mb-4 rounded-control border border-[#FFD1D4] bg-[#FFF5F5] px-4 py-3 text-[13px] text-[#B41822]"
        >
          {submitError}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <form onSubmit={handleSubmit} className="space-y-5 lg:col-span-7">
          <div className="rounded-card border border-line bg-white p-4 sm:p-5">
            <h2 className="text-[14px] font-bold text-ink-strong">Item details</h2>

            <div className="mt-4 space-y-4">
              <div>
                <label htmlFor="sell-title" className="block text-[13px] font-medium text-ink-strong">
                  Title <span className="text-brand-red">*</span>
                </label>
                <input
                  id="sell-title"
                  type="text"
                  required
                  minLength={2}
                  maxLength={160}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Sony WH-1000XM5 Wireless Headphones"
                  className="mt-1.5 h-10 w-full rounded-control border border-line bg-white px-3 text-[14px] text-ink-strong placeholder:text-ink-secondary focus:border-ink-strong focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="sell-category" className="block text-[13px] font-medium text-ink-strong">
                    Category <span className="text-brand-red">*</span>
                  </label>
                  <select
                    id="sell-category"
                    value={categoryId}
                    onChange={(e) => setCategoryId(Number(e.target.value))}
                    className="mt-1.5 h-10 w-full rounded-control border border-line bg-white px-3 text-[14px] text-ink-strong focus:border-ink-strong focus:outline-none"
                  >
                    {DEFAULT_CATEGORIES.map((cat) => (
                      <option key={cat.id} value={cat.id}>
                        {cat.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="sell-brand" className="block text-[13px] font-medium text-ink-strong">
                    Brand
                  </label>
                  <input
                    id="sell-brand"
                    type="text"
                    maxLength={80}
                    value={brand}
                    onChange={(e) => setBrand(e.target.value)}
                    placeholder="e.g. Apple, Nike, Sony"
                    className="mt-1.5 h-10 w-full rounded-control border border-line bg-white px-3 text-[14px] text-ink-strong placeholder:text-ink-secondary focus:border-ink-strong focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <span className="block text-[13px] font-medium text-ink-strong">
                  Condition <span className="text-brand-red">*</span>
                </span>
                <div className="mt-1.5 grid grid-cols-2 gap-2 sm:grid-cols-5">
                  {[1, 2, 3, 4, 5].map((lvl) => {
                    const active = condition === lvl;
                    return (
                      <button
                        key={lvl}
                        type="button"
                        onClick={() => setCondition(lvl)}
                        aria-pressed={active}
                        className={`rounded-control border px-2.5 py-2 text-left text-[12px] transition-colors ${
                          active
                            ? "border-ink-strong bg-ink-strong text-white"
                            : "border-line bg-white text-ink-primary hover:bg-surface-muted"
                        }`}
                      >
                        <div className="font-semibold">{CONDITION_LABELS[lvl].label}</div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label htmlFor="sell-description" className="block text-[13px] font-medium text-ink-strong">
                  Description
                </label>
                <textarea
                  id="sell-description"
                  rows={4}
                  maxLength={4000}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Include model specs, size, flaws, or included accessories (helps price estimation)."
                  className="mt-1.5 w-full rounded-control border border-line bg-white p-3 text-[14px] text-ink-strong placeholder:text-ink-secondary focus:border-ink-strong focus:outline-none"
                />
              </div>

              <div>
                <span className="block text-[13px] font-medium text-ink-strong">
                  Thumbnail artwork
                </span>
                <div className="mt-1.5 flex items-center gap-2.5">
                  {[1, 2, 3, 4, 5].map((variant) => {
                    const src = `/placeholders/${selectedCategory.slug}-${variant}.png`;
                    const active = imageVariant === variant;
                    return (
                      <button
                        key={variant}
                        type="button"
                        onClick={() => setImageVariant(variant)}
                        aria-label={`Select thumbnail style ${variant}`}
                        aria-pressed={active}
                        className={`relative h-14 w-14 overflow-hidden rounded-control border-2 ${
                          active ? "border-brand-red" : "border-line hover:border-ink-secondary"
                        }`}
                      >
                        <Image
                          src={src}
                          alt={`${selectedCategory.name} thumbnail ${variant}`}
                          fill
                          sizes="56px"
                          className="object-cover"
                        />
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-card border border-line bg-white p-4 sm:p-5">
            <h2 className="text-[14px] font-bold text-ink-strong">Shipping & pricing</h2>

            <div className="mt-4 space-y-4">
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => setShippingPaidBySeller(true)}
                  aria-pressed={shippingPaidBySeller}
                  className={`rounded-control border p-3 text-left transition-colors ${
                    shippingPaidBySeller
                      ? "border-ink-strong bg-surface-muted"
                      : "border-line bg-white hover:bg-surface-muted"
                  }`}
                >
                  <div className="text-[13px] font-semibold text-ink-strong">
                    Free shipping (seller pays)
                  </div>
                  <div className="mt-0.5 text-[12px] text-ink-secondary">
                    Often attracts faster offers on Circulate
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => setShippingPaidBySeller(false)}
                  aria-pressed={!shippingPaidBySeller}
                  className={`rounded-control border p-3 text-left transition-colors ${
                    !shippingPaidBySeller
                      ? "border-ink-strong bg-surface-muted"
                      : "border-line bg-white hover:bg-surface-muted"
                  }`}
                >
                  <div className="text-[13px] font-semibold text-ink-strong">
                    Buyer pays shipping
                  </div>
                  <div className="mt-0.5 text-[12px] text-ink-secondary">
                    Lower item price, buyer covers carrier fee
                  </div>
                </button>
              </div>

              <div>
                <label htmlFor="sell-price" className="block text-[13px] font-medium text-ink-strong">
                  Your asking price (USD) <span className="text-brand-red">*</span>
                </label>
                <div className="relative mt-1.5">
                  <span
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[15px] font-semibold text-ink-secondary"
                    aria-hidden="true"
                  >
                    $
                  </span>
                  <input
                    id="sell-price"
                    type="number"
                    min="1"
                    step="0.01"
                    required
                    inputMode="decimal"
                    value={priceInput}
                    onChange={(e) => setPriceInput(e.target.value)}
                    placeholder="0.00"
                    className="tabular-nums h-11 w-full rounded-control border border-line bg-white pl-7 pr-3 text-[16px] font-bold text-ink-strong placeholder:font-normal placeholder:text-ink-secondary focus:border-ink-strong focus:outline-none"
                  />
                </div>
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="h-11 w-full rounded-control bg-brand-cta text-[14px] font-bold text-white transition-colors hover:bg-brand-cta-hover disabled:opacity-60"
          >
            {submitting ? "Publishing listing..." : "List item on Circulate"}
          </button>
        </form>

        <aside className="lg:col-span-5">
          <div className="sticky top-20 rounded-card border border-line bg-surface-muted p-4 sm:p-5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-brand-blue/25 text-[#0B6A94]">
                  <SparkleIcon className="h-3.5 w-3.5" />
                </span>
                <h2 className="text-[14px] font-bold text-ink-strong">
                  Suggested price
                </h2>
              </div>
              {suggestion?.model_version && (
                <span className="rounded-control border border-line bg-white px-2 py-0.5 text-[11px] font-medium text-ink-secondary">
                  {suggestion.model_version}
                </span>
              )}
            </div>

            <div className="mt-4 rounded-control border border-line bg-white p-4">
              {title.trim().length < 2 ? (
                <p className="text-[13px] text-ink-secondary">
                  Start typing an item title (at least 2 characters) to compute a live ML price range based on condition, brand, and description.
                </p>
              ) : suggestLoading ? (
                <div className="space-y-2.5" aria-busy="true">
                  <div className="h-7 w-28 animate-pulse rounded bg-surface-muted" />
                  <div className="h-4 w-44 animate-pulse rounded bg-surface-muted" />
                  <div className="h-9 w-full animate-pulse rounded bg-surface-muted" />
                </div>
              ) : suggestion?.ml_status === "ok" && suggestion.suggested_price !== null ? (
                <div>
                  <div className="tabular-nums text-[28px] font-bold tracking-tight text-ink-strong">
                    {formatUSD(suggestion.suggested_price)}
                  </div>
                  {suggestion.low !== null && suggestion.high !== null && (
                    <p className="tabular-nums mt-0.5 text-[12px] text-ink-secondary">
                      Typical range: {formatUSD(suggestion.low)} – {formatUSD(suggestion.high)}
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={applySuggestedPrice}
                    className="mt-3.5 h-9 w-full rounded-control border border-ink-strong bg-white px-3 text-[13px] font-semibold text-ink-strong transition-colors hover:bg-surface-muted"
                  >
                    Use this price ({formatUSD(suggestion.suggested_price)})
                  </button>
                </div>
              ) : (
                <div role="status">
                  <div className="text-[14px] font-semibold text-ink-strong">
                    Price suggestion unavailable
                  </div>
                  <p className="mt-1 text-[12px] text-ink-secondary">
                    The ML pricing service is currently degraded or unreachable. You can still enter your own price and publish without interruption.
                  </p>
                </div>
              )}
            </div>

            <div className="mt-4 flex items-center gap-3 rounded-control border border-line bg-white p-3">
              <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-control border border-line bg-surface-muted">
                <Image
                  src={imageUrl}
                  alt="Listing preview"
                  fill
                  sizes="56px"
                  className="object-cover"
                />
              </div>
              <div className="min-w-0">
                <div className="truncate text-[13px] font-semibold text-ink-strong">
                  {title.trim() || "Untitled listing"}
                </div>
                <div className="mt-0.5 text-[12px] text-ink-secondary">
                  {selectedCategory.name} · {CONDITION_LABELS[condition].label}
                </div>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

export default function SellPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-5xl px-3 py-8 text-[14px] text-ink-secondary">Loading composer...</div>}>
      <SellFormInner />
    </Suspense>
  );
}
