import type {
  CreateListingPayload,
  CreateListingResponse,
  HealthStatus,
  ListingDetail,
  ListingPage,
  SuggestResponse,
} from "./types";

export function getApiBaseUrl(): string {
  if (typeof window === "undefined") {
    return (
      process.env.INTERNAL_API_URL ||
      process.env.NEXT_PUBLIC_API_URL ||
      "http://localhost:8080"
    );
  }
  return process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080";
}

async function fetchWithSlowNotice(
  url: string,
  init: RequestInit = {},
  onSlow?: () => void
): Promise<Response> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  if (onSlow) {
    timer = setTimeout(onSlow, 2500);
  }
  try {
    return await fetch(url, init);
  } finally {
    if (timer) clearTimeout(timer);
  }
}

export interface ListingsQuery {
  q?: string;
  category?: string;
  min?: string;
  max?: string;
  cursor?: string;
  limit?: number;
}

export async function fetchListings(
  query: ListingsQuery = {},
  onSlow?: () => void
): Promise<ListingPage> {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.category && query.category !== "all") params.set("category", query.category);
  if (query.min) params.set("min", query.min);
  if (query.max) params.set("max", query.max);
  if (query.cursor) params.set("cursor", query.cursor);
  params.set("limit", String(query.limit ?? 25));

  const res = await fetchWithSlowNotice(
    `${getApiBaseUrl()}/listings?${params.toString()}`,
    { cache: "no-store" },
    onSlow
  );
  if (!res.ok) {
    throw new Error(`Failed to load listings (${res.status})`);
  }
  return res.json();
}

export async function fetchListingDetail(id: string | number): Promise<ListingDetail | null> {
  const res = await fetch(`${getApiBaseUrl()}/listings/${id}`, {
    cache: "no-store",
  });
  if (res.status === 404) return null;
  if (!res.ok) {
    throw new Error(`Failed to load listing (${res.status})`);
  }
  return res.json();
}

export async function suggestPrice(
  payload: {
    name: string;
    item_description: string;
    category_name: string;
    category_id?: number;
    brand_name: string;
    item_condition_id: number;
    shipping: number;
  },
  signal?: AbortSignal,
  onSlow?: () => void
): Promise<SuggestResponse> {
  const res = await fetchWithSlowNotice(
    `${getApiBaseUrl()}/suggest`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    },
    onSlow
  );
  if (!res.ok) {
    return {
      suggested_price: null,
      low: null,
      high: null,
      model_version: null,
      ml_status: "degraded",
    };
  }
  return res.json();
}

export async function createListing(
  payload: CreateListingPayload,
  onSlow?: () => void
): Promise<CreateListingResponse> {
  const res = await fetchWithSlowNotice(
    `${getApiBaseUrl()}/listings`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    onSlow
  );
  if (!res.ok) {
    const body = await res.json().catch(() => ({ error: "Failed to publish listing" }));
    throw new Error(body.error || `Failed to publish listing (${res.status})`);
  }
  return res.json();
}

export async function fetchHealthz(onSlow?: () => void): Promise<HealthStatus> {
  const res = await fetchWithSlowNotice(
    `${getApiBaseUrl()}/healthz`,
    { cache: "no-store" },
    onSlow
  );
  if (!res.ok && res.status !== 503) {
    throw new Error(`Status check failed (${res.status})`);
  }
  return res.json();
}
