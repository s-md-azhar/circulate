# Analytical SQL Queries (`/db/queries.md`)

Five production-grade PostgreSQL analytical queries demonstrating CTEs, window functions, and percentile aggregations on the `listings` and `categories` schema.

---

## 1. Top Categories by Inventory Share & GMV

Ranks categories by active listing volume and gross listing value while computing each category's share of total marketplace inventory using a window sum.

```sql
WITH category_stats AS (
    SELECT
        c.id AS category_id,
        c.name AS category_name,
        COUNT(l.id) AS listing_count,
        COALESCE(SUM(l.price_cents), 0) AS total_gmv_cents,
        COALESCE(ROUND(AVG(l.price_cents) / 100.0, 2), 0) AS avg_price_usd
    FROM categories c
    LEFT JOIN listings l ON l.category_id = c.id
    GROUP BY c.id, c.name
)
SELECT
    DENSE_RANK() OVER (ORDER BY listing_count DESC, total_gmv_cents DESC) AS volume_rank,
    category_name,
    listing_count,
    ROUND(
        100.0 * listing_count / NULLIF(SUM(listing_count) OVER (), 0),
        2
    ) AS inventory_share_pct,
    ROUND(total_gmv_cents / 100.0, 2) AS total_gmv_usd,
    avg_price_usd
FROM category_stats
ORDER BY volume_rank, category_name;
```

---

## 2. Listing Price vs. ML Suggested Price Delta

Measures how closely sellers price items relative to the ML service's recommendation (`suggested_price_cents`) across categories and shipping modes.

```sql
WITH price_deltas AS (
    SELECT
        l.id,
        c.name AS category_name,
        l.title,
        l.shipping_paid_by_seller,
        l.price_cents / 100.0 AS listed_usd,
        l.suggested_price_cents / 100.0 AS suggested_usd,
        (l.price_cents - l.suggested_price_cents) / 100.0 AS delta_usd,
        ROUND(
            100.0 * (l.price_cents - l.suggested_price_cents) / l.suggested_price_cents,
            2
        ) AS delta_pct
    FROM listings l
    JOIN categories c ON c.id = l.category_id
    WHERE l.suggested_price_cents IS NOT NULL
)
SELECT
    category_name,
    COUNT(*) AS scored_listings,
    ROUND(AVG(delta_usd), 2) AS mean_signed_delta_usd,
    ROUND(AVG(ABS(delta_usd)), 2) AS mean_abs_error_usd,
    ROUND(AVG(delta_pct), 2) AS mean_pct_markup,
    COUNT(*) FILTER (WHERE ABS(delta_pct) <= 15.0) AS within_15pct_count
FROM price_deltas
GROUP BY category_name
ORDER BY mean_abs_error_usd ASC;
```

---

## 3. Median (p50) and 90th-Percentile (p90) Price per Category

Uses ordered-set aggregate functions (`PERCENTILE_CONT`) inside a CTE to expose price skew (mean vs. median) for each category.

```sql
WITH category_percentiles AS (
    SELECT
        c.name AS category_name,
        COUNT(l.id) AS listing_count,
        ROUND((AVG(l.price_cents) / 100.0)::numeric, 2) AS mean_usd,
        ROUND((PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY l.price_cents) / 100.0)::numeric, 2) AS p50_usd,
        ROUND((PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY l.price_cents) / 100.0)::numeric, 2) AS p90_usd,
        ROUND((MIN(l.price_cents) / 100.0)::numeric, 2) AS min_usd,
        ROUND((MAX(l.price_cents) / 100.0)::numeric, 2) AS max_usd
    FROM categories c
    JOIN listings l ON l.category_id = c.id
    GROUP BY c.id, c.name
)
SELECT
    category_name,
    listing_count,
    min_usd,
    p50_usd,
    mean_usd,
    p90_usd,
    max_usd,
    ROUND(p90_usd - p50_usd, 2) AS upper_tail_spread_usd
FROM category_percentiles
ORDER BY p50_usd DESC;
```

---

## 4. Newest Listings per Category (Top-3 Merchandising Shelf)

Extracts the 3 most recently created items per category using `ROW_NUMBER()` over the same `(category_id, created_at DESC, id DESC)` ordering backed by `idx_listings_category_created_id`.

```sql
WITH ranked_recent AS (
    SELECT
        l.id,
        c.name AS category_name,
        l.title,
        l.brand,
        ROUND(l.price_cents / 100.0, 2) AS price_usd,
        l.condition,
        l.created_at,
        ROW_NUMBER() OVER (
            PARTITION BY l.category_id
            ORDER BY l.created_at DESC, l.id DESC
        ) AS recency_rank
    FROM listings l
    JOIN categories c ON c.id = l.category_id
)
SELECT
    category_name,
    recency_rank,
    id AS listing_id,
    title,
    brand,
    price_usd,
    condition,
    created_at
FROM ranked_recent
WHERE recency_rank <= 3
ORDER BY category_name, recency_rank;
```

---

## 5. Brand Price Rank Within Each Category

Ranks known brands within each category by average asking price (filtering out `'unknown'` and single-item noise) using `DENSE_RANK()` and comparing against the category average via a window function.

```sql
WITH brand_summary AS (
    SELECT
        l.category_id,
        c.name AS category_name,
        l.brand,
        COUNT(*) AS item_count,
        ROUND(AVG(l.price_cents) / 100.0, 2) AS brand_avg_usd
    FROM listings l
    JOIN categories c ON c.id = l.category_id
    WHERE LOWER(l.brand) <> 'unknown'
    GROUP BY l.category_id, c.name, l.brand
    HAVING COUNT(*) >= 2
)
SELECT
    category_name,
    DENSE_RANK() OVER (
        PARTITION BY category_id
        ORDER BY brand_avg_usd DESC
    ) AS price_rank,
    brand,
    item_count,
    brand_avg_usd,
    ROUND(
        brand_avg_usd - AVG(brand_avg_usd) OVER (PARTITION BY category_id),
        2
    ) AS diff_vs_category_brand_avg_usd
FROM brand_summary
ORDER BY category_name, price_rank, brand;
```
