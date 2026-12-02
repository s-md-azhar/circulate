package repository

import (
	"context"
	"encoding/base64"
	"errors"
	"fmt"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/s-md-azhar/circulate/api/internal/model"
)

var (
	// ErrNotFound is returned when a listing or category does not exist.
	ErrNotFound = errors.New("resource not found")
	// ErrInvalidCursor is returned when a keyset pagination cursor is malformed.
	ErrInvalidCursor = errors.New("invalid pagination cursor")
)

// ListingRepository defines persistence operations for Circulate.
type ListingRepository interface {
	ListListings(ctx context.Context, filter model.ListingFilter) ([]model.Listing, *string, error)
	GetListingByID(ctx context.Context, id int64) (model.Listing, error)
	ListSimilarListings(ctx context.Context, categoryID int, excludeID int64, limit int) ([]model.Listing, error)
	CreateListing(ctx context.Context, input model.CreateListingInput, suggestedPriceCents *int64) (model.Listing, error)
	GetCategory(ctx context.Context, id int, slug string) (model.Category, error)
	ListCategories(ctx context.Context) ([]model.Category, error)
	Ping(ctx context.Context) error
}

// PostgresRepository implements ListingRepository using pgxpool.
type PostgresRepository struct {
	pool *pgxpool.Pool
}

// NewPostgresRepository wraps a pgxpool connection pool.
func NewPostgresRepository(pool *pgxpool.Pool) *PostgresRepository {
	return &PostgresRepository{pool: pool}
}

// EncodeCursor creates an opaque URL-safe cursor from (created_at, id).
func EncodeCursor(createdAt time.Time, id int64) string {
	raw := fmt.Sprintf("%d|%d", createdAt.UTC().UnixMicro(), id)
	return base64.RawURLEncoding.EncodeToString([]byte(raw))
}

// DecodeCursor parses an opaque cursor back into (created_at, id).
func DecodeCursor(cursor string) (time.Time, int64, error) {
	decoded, err := base64.RawURLEncoding.DecodeString(cursor)
	if err != nil {
		return time.Time{}, 0, ErrInvalidCursor
	}
	parts := strings.Split(string(decoded), "|")
	if len(parts) != 2 {
		return time.Time{}, 0, ErrInvalidCursor
	}
	micros, err := strconv.ParseInt(parts[0], 10, 64)
	if err != nil {
		return time.Time{}, 0, ErrInvalidCursor
	}
	id, err := strconv.ParseInt(parts[1], 10, 64)
	if err != nil || id <= 0 {
		return time.Time{}, 0, ErrInvalidCursor
	}
	return time.UnixMicro(micros).UTC(), id, nil
}

// Ping verifies database connectivity.
func (r *PostgresRepository) Ping(ctx context.Context) error {
	return r.pool.Ping(ctx)
}

// ListCategories returns all marketplace categories ordered by ID.
func (r *PostgresRepository) ListCategories(ctx context.Context) ([]model.Category, error) {
	rows, err := r.pool.Query(ctx, `SELECT id, name, slug FROM categories ORDER BY id ASC`)
	if err != nil {
		return nil, fmt.Errorf("list categories: %w", err)
	}
	defer rows.Close()

	var categories []model.Category
	for rows.Next() {
		var c model.Category
		if err := rows.Scan(&c.ID, &c.Name, &c.Slug); err != nil {
			return nil, fmt.Errorf("scan category: %w", err)
		}
		categories = append(categories, c)
	}
	return categories, rows.Err()
}

// GetCategory resolves a category by numeric ID or slug.
func (r *PostgresRepository) GetCategory(ctx context.Context, id int, slug string) (model.Category, error) {
	var c model.Category
	var err error
	if id > 0 {
		err = r.pool.QueryRow(ctx, `SELECT id, name, slug FROM categories WHERE id = $1`, id).Scan(&c.ID, &c.Name, &c.Slug)
	} else {
		err = r.pool.QueryRow(ctx, `SELECT id, name, slug FROM categories WHERE slug = $1`, strings.TrimSpace(strings.ToLower(slug))).Scan(&c.ID, &c.Name, &c.Slug)
	}
	if errors.Is(err, pgx.ErrNoRows) {
		return model.Category{}, ErrNotFound
	}
	if err != nil {
		return model.Category{}, fmt.Errorf("get category: %w", err)
	}
	return c, nil
}

// ListListings executes keyset-paginated search and filter queries against Postgres.
func (r *PostgresRepository) ListListings(ctx context.Context, filter model.ListingFilter) ([]model.Listing, *string, error) {
	limit := filter.Limit
	if limit <= 0 || limit > 60 {
		limit = 24
	}

	var conditions []string
	var args []any
	argIdx := 1

	if q := strings.TrimSpace(filter.Query); q != "" {
		conditions = append(conditions, fmt.Sprintf("(l.title ILIKE $%d OR l.brand ILIKE $%d)", argIdx, argIdx))
		args = append(args, "%"+q+"%")
		argIdx++
	}

	if cat := strings.TrimSpace(filter.Category); cat != "" && !strings.EqualFold(cat, "all") {
		if catID, err := strconv.Atoi(cat); err == nil {
			conditions = append(conditions, fmt.Sprintf("l.category_id = $%d", argIdx))
			args = append(args, catID)
		} else {
			conditions = append(conditions, fmt.Sprintf("c.slug = $%d", argIdx))
			args = append(args, strings.ToLower(cat))
		}
		argIdx++
	}

	if filter.MinPriceCents != nil {
		conditions = append(conditions, fmt.Sprintf("l.price_cents >= $%d", argIdx))
		args = append(args, *filter.MinPriceCents)
		argIdx++
	}

	if filter.MaxPriceCents != nil {
		conditions = append(conditions, fmt.Sprintf("l.price_cents <= $%d", argIdx))
		args = append(args, *filter.MaxPriceCents)
		argIdx++
	}

	if filter.Cursor != "" {
		cursorTime, cursorID, err := DecodeCursor(filter.Cursor)
		if err != nil {
			return nil, nil, err
		}
		conditions = append(conditions, fmt.Sprintf("(l.created_at, l.id) < ($%d, $%d)", argIdx, argIdx+1))
		args = append(args, cursorTime, cursorID)
		argIdx += 2
	}

	whereClause := ""
	if len(conditions) > 0 {
		whereClause = "WHERE " + strings.Join(conditions, " AND ")
	}

	query := fmt.Sprintf(`
		SELECT
			l.id, l.title, l.description, l.price_cents, l.condition, l.brand,
			l.category_id, c.name, c.slug, l.shipping_paid_by_seller,
			l.suggested_price_cents, l.image_url, l.created_at
		FROM listings l
		JOIN categories c ON c.id = l.category_id
		%s
		ORDER BY l.created_at DESC, l.id DESC
		LIMIT $%d
	`, whereClause, argIdx)
	args = append(args, limit+1)

	rows, err := r.pool.Query(ctx, query, args...)
	if err != nil {
		return nil, nil, fmt.Errorf("query listings: %w", err)
	}
	defer rows.Close()

	items := make([]model.Listing, 0, limit)
	for rows.Next() {
		item, err := scanListing(rows)
		if err != nil {
			return nil, nil, err
		}
		items = append(items, item)
	}
	if err := rows.Err(); err != nil {
		return nil, nil, fmt.Errorf("iterate listings: %w", err)
	}

	var nextCursor *string
	if len(items) > limit {
		items = items[:limit]
		last := items[len(items)-1]
		c := EncodeCursor(last.CreatedAt, last.ID)
		nextCursor = &c
	}

	return items, nextCursor, nil
}

// GetListingByID retrieves a single listing by ID.
func (r *PostgresRepository) GetListingByID(ctx context.Context, id int64) (model.Listing, error) {
	row := r.pool.QueryRow(ctx, `
		SELECT
			l.id, l.title, l.description, l.price_cents, l.condition, l.brand,
			l.category_id, c.name, c.slug, l.shipping_paid_by_seller,
			l.suggested_price_cents, l.image_url, l.created_at
		FROM listings l
		JOIN categories c ON c.id = l.category_id
		WHERE l.id = $1
	`, id)

	item, err := scanListing(row)
	if errors.Is(err, pgx.ErrNoRows) {
		return model.Listing{}, ErrNotFound
	}
	if err != nil {
		return model.Listing{}, fmt.Errorf("get listing by id: %w", err)
	}
	return item, nil
}

// ListSimilarListings returns recent listings in the same category excluding the given ID.
func (r *PostgresRepository) ListSimilarListings(ctx context.Context, categoryID int, excludeID int64, limit int) ([]model.Listing, error) {
	if limit <= 0 {
		limit = 5
	}
	rows, err := r.pool.Query(ctx, `
		SELECT
			l.id, l.title, l.description, l.price_cents, l.condition, l.brand,
			l.category_id, c.name, c.slug, l.shipping_paid_by_seller,
			l.suggested_price_cents, l.image_url, l.created_at
		FROM listings l
		JOIN categories c ON c.id = l.category_id
		WHERE l.category_id = $1 AND l.id <> $2
		ORDER BY l.created_at DESC, l.id DESC
		LIMIT $3
	`, categoryID, excludeID, limit)
	if err != nil {
		return nil, fmt.Errorf("list similar listings: %w", err)
	}
	defer rows.Close()

	similar := make([]model.Listing, 0, limit)
	for rows.Next() {
		item, err := scanListing(rows)
		if err != nil {
			return nil, err
		}
		similar = append(similar, item)
	}
	return similar, rows.Err()
}

// CreateListing inserts a new listing and returns the persisted record with joined category metadata.
func (r *PostgresRepository) CreateListing(ctx context.Context, input model.CreateListingInput, suggestedPriceCents *int64) (model.Listing, error) {
	var id int64
	err := r.pool.QueryRow(ctx, `
		INSERT INTO listings (
			title, description, price_cents, condition, brand,
			category_id, shipping_paid_by_seller, suggested_price_cents, image_url
		) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
		RETURNING id
	`,
		input.Title,
		input.Description,
		input.PriceCents,
		input.Condition,
		input.Brand,
		input.CategoryID,
		input.ShippingPaidBySeller,
		suggestedPriceCents,
		input.ImageURL,
	).Scan(&id)
	if err != nil {
		return model.Listing{}, fmt.Errorf("insert listing: %w", err)
	}
	return r.GetListingByID(ctx, id)
}

type rowScanner interface {
	Scan(dest ...any) error
}

func scanListing(row rowScanner) (model.Listing, error) {
	var item model.Listing
	err := row.Scan(
		&item.ID,
		&item.Title,
		&item.Description,
		&item.PriceCents,
		&item.Condition,
		&item.Brand,
		&item.CategoryID,
		&item.CategoryName,
		&item.CategorySlug,
		&item.ShippingPaidBySeller,
		&item.SuggestedPriceCents,
		&item.ImageURL,
		&item.CreatedAt,
	)
	if err != nil {
		return model.Listing{}, err
	}
	item.CreatedAt = item.CreatedAt.UTC()
	return item, nil
}
