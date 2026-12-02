DROP INDEX IF EXISTS idx_listings_price_cents;
DROP INDEX IF EXISTS idx_listings_title_trgm;
DROP INDEX IF EXISTS idx_listings_created_id;
DROP INDEX IF EXISTS idx_listings_category_created_id;

DROP TABLE IF EXISTS listings;
DROP TABLE IF EXISTS categories;
