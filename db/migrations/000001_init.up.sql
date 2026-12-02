-- Initial schema for Circulate C2C marketplace
-- Enables pg_trgm for fast substring matching on listing titles.

CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS listings (
    id BIGSERIAL PRIMARY KEY,
    title TEXT NOT NULL CHECK (char_length(btrim(title)) BETWEEN 2 AND 160),
    description TEXT NOT NULL DEFAULT '' CHECK (char_length(description) <= 4000),
    price_cents BIGINT NOT NULL CHECK (price_cents > 0),
    condition SMALLINT NOT NULL CHECK (condition BETWEEN 1 AND 5),
    brand TEXT NOT NULL DEFAULT 'unknown' CHECK (char_length(btrim(brand)) BETWEEN 1 AND 80),
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    shipping_paid_by_seller BOOLEAN NOT NULL DEFAULT FALSE,
    suggested_price_cents BIGINT CHECK (suggested_price_cents IS NULL OR suggested_price_cents > 0),
    image_url TEXT NOT NULL CHECK (char_length(btrim(image_url)) > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Supports category-filtered feed browsing with deterministic keyset pagination:
-- WHERE category_id = $1 AND (created_at, id) < ($2, $3) ORDER BY created_at DESC, id DESC
CREATE INDEX IF NOT EXISTS idx_listings_category_created_id
    ON listings (category_id, created_at DESC, id DESC);

-- Supports unfiltered home feed browsing with deterministic keyset pagination:
-- WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC
CREATE INDEX IF NOT EXISTS idx_listings_created_id
    ON listings (created_at DESC, id DESC);

-- Supports fast ILIKE '%term%' title search via trigram GIN index without sequential table scans.
CREATE INDEX IF NOT EXISTS idx_listings_title_trgm
    ON listings USING GIN (title gin_trgm_ops);

-- Supports min/max price range filtering in browse queries.
CREATE INDEX IF NOT EXISTS idx_listings_price_cents
    ON listings (price_cents);
