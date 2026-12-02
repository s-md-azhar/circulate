package repository

import (
	"context"
	"os"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/s-md-azhar/circulate/api/internal/model"
)

func TestPostgresRepositoryIntegration(t *testing.T) {
	dsn := os.Getenv("TEST_DATABASE_URL")
	if dsn == "" {
		dsn = os.Getenv("DATABASE_URL")
	}
	if dsn == "" {
		t.Skip("TEST_DATABASE_URL / DATABASE_URL not set; skipping Postgres integration test")
	}

	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()

	pool, err := pgxpool.New(ctx, dsn)
	if err != nil {
		t.Fatalf("connect pgxpool: %v", err)
	}
	t.Cleanup(pool.Close)

	if err := pool.Ping(ctx); err != nil {
		t.Skipf("postgres not reachable (%v); skipping integration test", err)
	}

	repo := NewPostgresRepository(pool)

	// Ensure schema category exists (safe idempotent insert for test isolation)
	_, err = pool.Exec(ctx, `INSERT INTO categories (id, name, slug) VALUES (1, 'Women', 'women') ON CONFLICT (slug) DO NOTHING`)
	if err != nil {
		t.Fatalf("ensure category: %v", err)
	}
	cat, err := repo.GetCategory(ctx, 0, "women")
	if err != nil {
		t.Fatalf("get category: %v", err)
	}

	created, err := repo.CreateListing(ctx, model.CreateListingInput{
		Title:                "Integration Test Silk Scarf",
		Description:          "Verified against real PostgreSQL",
		PriceCents:           3400,
		Condition:            2,
		Brand:                "Madewell",
		CategoryID:           cat.ID,
		ShippingPaidBySeller: true,
		ImageURL:             "/placeholders/women-1.png",
	}, nil)
	if err != nil {
		t.Fatalf("create listing: %v", err)
	}
	t.Cleanup(func() {
		_, _ = pool.Exec(context.Background(), `DELETE FROM listings WHERE id = $1`, created.ID)
	})

	fetched, err := repo.GetListingByID(ctx, created.ID)
	if err != nil || fetched.Title != created.Title {
		t.Fatalf("get listing by id failed: err=%v item=%+v", err, fetched)
	}

	// Verify keyset pagination and search query match the newly created row
	page1, cursor1, err := repo.ListListings(ctx, model.ListingFilter{
		Query:    "Integration Test Silk",
		Category: "women",
		Limit:    1,
	})
	if err != nil || len(page1) != 1 || page1[0].ID != created.ID {
		t.Fatalf("expected created listing in search results: err=%v items=%+v", err, page1)
	}
	if cursor1 != nil {
		page2, _, err := repo.ListListings(ctx, model.ListingFilter{
			Query:    "Integration Test Silk",
			Category: "women",
			Cursor:   *cursor1,
			Limit:    1,
		})
		if err != nil {
			t.Fatalf("second page failed: %v", err)
		}
		for _, item := range page2 {
			if item.ID == created.ID {
				t.Fatalf("keyset pagination repeated item %d", created.ID)
			}
		}
	}
}
