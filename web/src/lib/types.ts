export interface Category {
  id: number;
  name: string;
  slug: string;
}

export interface Listing {
  id: number;
  title: string;
  description: string;
  price_cents: number;
  condition: number;
  brand: string;
  category_id: number;
  category_name: string;
  category_slug: string;
  shipping_paid_by_seller: boolean;
  suggested_price_cents: number | null;
  image_url: string;
  created_at: string;
}

export interface ListingPage {
  items: Listing[];
  next_cursor: string | null;
  categories: Category[];
}

export interface ListingDetail extends Listing {
  similar: Listing[];
}

export interface SuggestResponse {
  suggested_price: number | null;
  low: number | null;
  high: number | null;
  model_version: string | null;
  ml_status: "ok" | "degraded";
}

export interface CreateListingPayload {
  title: string;
  description: string;
  price_cents: number;
  condition: number;
  brand: string;
  category_id: number;
  shipping_paid_by_seller: boolean;
  image_url: string;
}

export interface CreateListingResponse extends Listing {
  suggested_price: number | null;
  ml_status: "ok" | "degraded";
}

export interface HealthStatus {
  status: string;
  api: { status: string };
  db: { status: string; latency_ms: number };
  ml: {
    status: string;
    latency_ms: number;
    breaker_state: string;
    consecutive_failures: number;
    model_version?: string;
    rmsle?: number;
    data_source?: string;
    trained_at?: string;
    training_rows?: number;
    feature_count?: number;
  };
}

export const DEFAULT_CATEGORIES: Category[] = [
  { id: 1, name: "Women", slug: "women" },
  { id: 2, name: "Beauty", slug: "beauty" },
  { id: 3, name: "Kids", slug: "kids" },
  { id: 4, name: "Electronics", slug: "electronics" },
  { id: 5, name: "Men", slug: "men" },
  { id: 6, name: "Home", slug: "home" },
  { id: 7, name: "Vintage & Collectibles", slug: "vintage-collectibles" },
  { id: 8, name: "Sports & Outdoors", slug: "sports-outdoors" },
];

export const CONDITION_LABELS: Record<number, { label: string; hint: string }> = {
  1: { label: "New with tags", hint: "Unused with original tags or seal" },
  2: { label: "Like new", hint: "Mint, used once or twice without flaws" },
  3: { label: "Good", hint: "Gently used with minor normal wear" },
  4: { label: "Fair", hint: "Visible wear or cosmetic marks, fully functional" },
  5: { label: "Poor", hint: "Heavy wear or for parts/repair" },
};

export function formatPriceCents(cents: number): string {
  const dollars = cents / 100;
  if (Number.isInteger(dollars)) {
    return `$${dollars.toLocaleString("en-US")}`;
  }
  return `$${dollars.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function formatUSD(amount: number): string {
  return `$${amount.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}
