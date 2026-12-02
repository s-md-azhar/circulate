package service

import (
	"context"
	"errors"
	"testing"
	"time"

	"github.com/s-md-azhar/circulate/api/internal/model"
	"github.com/s-md-azhar/circulate/api/internal/repository"
)

type stubRepo struct {
	categories map[int]model.Category
	slugIndex  map[string]model.Category
	listings   map[int64]model.Listing
	nextID     int64
	pingErr    error
	listItems  []model.Listing
	nextCursor *string
}

func newStubRepo() *stubRepo {
	cat1 := model.Category{ID: 1, Name: "Electronics", Slug: "electronics"}
	cat2 := model.Category{ID: 2, Name: "Women", Slug: "women"}
	return &stubRepo{
		categories: map[int]model.Category{1: cat1, 2: cat2},
		slugIndex:  map[string]model.Category{"electronics": cat1, "women": cat2},
		listings:   make(map[int64]model.Listing),
		nextID:     1,
	}
}

func (r *stubRepo) ListListings(_ context.Context, _ model.ListingFilter) ([]model.Listing, *string, error) {
	return r.listItems, r.nextCursor, nil
}

func (r *stubRepo) GetListingByID(_ context.Context, id int64) (model.Listing, error) {
	item, ok := r.listings[id]
	if !ok {
		return model.Listing{}, repository.ErrNotFound
	}
	return item, nil
}

func (r *stubRepo) ListSimilarListings(_ context.Context, categoryID int, excludeID int64, limit int) ([]model.Listing, error) {
	var out []model.Listing
	for _, item := range r.listings {
		if item.CategoryID == categoryID && item.ID != excludeID {
			out = append(out, item)
			if len(out) >= limit {
				break
			}
		}
	}
	return out, nil
}

func (r *stubRepo) CreateListing(_ context.Context, input model.CreateListingInput, suggestedPriceCents *int64) (model.Listing, error) {
	cat := r.categories[input.CategoryID]
	id := r.nextID
	r.nextID++
	item := model.Listing{
		ID:                   id,
		Title:                input.Title,
		Description:          input.Description,
		PriceCents:           input.PriceCents,
		Condition:            input.Condition,
		Brand:                input.Brand,
		CategoryID:           cat.ID,
		CategoryName:         cat.Name,
		CategorySlug:         cat.Slug,
		ShippingPaidBySeller: input.ShippingPaidBySeller,
		SuggestedPriceCents:  suggestedPriceCents,
		ImageURL:             input.ImageURL,
		CreatedAt:            time.Now().UTC(),
	}
	r.listings[id] = item
	return item, nil
}

func (r *stubRepo) GetCategory(_ context.Context, id int, slug string) (model.Category, error) {
	if id > 0 {
		if c, ok := r.categories[id]; ok {
			return c, nil
		}
		return model.Category{}, repository.ErrNotFound
	}
	if c, ok := r.slugIndex[slug]; ok {
		return c, nil
	}
	return model.Category{}, repository.ErrNotFound
}

func (r *stubRepo) ListCategories(_ context.Context) ([]model.Category, error) {
	var out []model.Category
	for _, c := range r.categories {
		out = append(out, c)
	}
	return out, nil
}

func (r *stubRepo) Ping(_ context.Context) error {
	return r.pingErr
}

type stubML struct {
	result model.SuggestResult
	err    error
	health model.MLHealth
}

func (m *stubML) Predict(_ context.Context, _ model.SuggestInput) (model.SuggestResult, error) {
	return m.result, m.err
}

func (m *stubML) HealthCheck(_ context.Context) model.MLHealth {
	return m.health
}

func ptrFloat(v float64) *float64 { return &v }
func ptrInt64(v int64) *int64     { return &v }
func ptrStr(v string) *string     { return &v }

func TestCreateListingValidation(t *testing.T) {
	cases := []struct {
		name  string
		input model.CreateListingInput
	}{
		{
			name:  "blank title",
			input: model.CreateListingInput{Title: "   ", PriceCents: 1000, Condition: 2, CategoryID: 1},
		},
		{
			name:  "single char title",
			input: model.CreateListingInput{Title: "A", PriceCents: 1000, Condition: 2, CategoryID: 1},
		},
		{
			name:  "zero price",
			input: model.CreateListingInput{Title: "Sony Headphones", PriceCents: 0, Condition: 2, CategoryID: 1},
		},
		{
			name:  "condition too high",
			input: model.CreateListingInput{Title: "Sony Headphones", PriceCents: 5000, Condition: 7, CategoryID: 1},
		},
		{
			name:  "missing category",
			input: model.CreateListingInput{Title: "Sony Headphones", PriceCents: 5000, Condition: 2},
		},
		{
			name:  "unknown category",
			input: model.CreateListingInput{Title: "Sony Headphones", PriceCents: 5000, Condition: 2, CategoryID: 999},
		},
	}

	svc := NewListingService(newStubRepo(), &stubML{})
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			_, err := svc.CreateListing(context.Background(), tc.input)
			var valErr ErrValidation
			if !errors.As(err, &valErr) {
				t.Fatalf("expected ErrValidation, got %v", err)
			}
		})
	}
}

func TestCreateListingSucceedsWithMLDown(t *testing.T) {
	repo := newStubRepo()
	downML := &stubML{
		err:    errors.New("connection refused"),
		result: model.SuggestResult{MLStatus: "degraded"},
	}
	svc := NewListingService(repo, downML)

	res, err := svc.CreateListing(context.Background(), model.CreateListingInput{
		Title:                "Apple AirPods Pro 2nd Gen",
		Description:          "Clean USB-C MagSafe case",
		PriceCents:           14500,
		Condition:            2,
		Brand:                "",
		CategoryID:           1,
		ShippingPaidBySeller: true,
	})
	if err != nil {
		t.Fatalf("expected listing creation to succeed with ML down, got %v", err)
	}
	if res.MLStatus != "degraded" {
		t.Fatalf("expected ml_status=degraded, got %s", res.MLStatus)
	}
	if res.SuggestedPrice != nil || res.SuggestedPriceCents != nil {
		t.Fatal("expected nil suggested price when ML is down")
	}
	if res.Brand != "unknown" {
		t.Fatalf("expected blank brand to default to 'unknown', got %q", res.Brand)
	}
	if res.ImageURL != "/placeholders/electronics-1.png" {
		t.Fatalf("expected default category placeholder, got %q", res.ImageURL)
	}
}

func TestCreateListingWithMLHealthy(t *testing.T) {
	repo := newStubRepo()
	healthyML := &stubML{
		result: model.SuggestResult{
			SuggestedPrice: ptrFloat(152.50),
			Low:            ptrFloat(125.00),
			High:           ptrFloat(180.00),
			ModelVersion:   ptrStr("ridge-v1.0.0"),
			MLStatus:       "ok",
		},
	}
	svc := NewListingService(repo, healthyML)

	res, err := svc.CreateListing(context.Background(), model.CreateListingInput{
		Title:      "Sony WH-1000XM5",
		PriceCents: 21000,
		Condition:  2,
		Brand:      "Sony",
		CategoryID: 1,
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res.MLStatus != "ok" {
		t.Fatalf("expected ml_status=ok, got %s", res.MLStatus)
	}
	if res.SuggestedPriceCents == nil || *res.SuggestedPriceCents != 15250 {
		t.Fatalf("expected suggested_price_cents=15250, got %v", res.SuggestedPriceCents)
	}
}

func TestSuggestTable(t *testing.T) {
	cases := []struct {
		name       string
		input      model.SuggestInput
		mlErr      error
		wantStatus string
		wantValErr bool
	}{
		{
			name:       "valid ml ok",
			input:      model.SuggestInput{Name: "Nike Dunk Low", CategoryID: 1, ItemConditionID: 2, Shipping: 1},
			wantStatus: "ok",
		},
		{
			name:       "valid ml degraded fallback",
			input:      model.SuggestInput{Name: "Nike Dunk Low", ItemConditionID: 2, Shipping: 0},
			mlErr:      errors.New("timeout"),
			wantStatus: "degraded",
		},
		{
			name:       "short name fails validation",
			input:      model.SuggestInput{Name: "X"},
			wantValErr: true,
		},
		{
			name:       "invalid shipping fails validation",
			input:      model.SuggestInput{Name: "Valid Name", Shipping: 3},
			wantValErr: true,
		},
	}

	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			ml := &stubML{
				err: tc.mlErr,
				result: model.SuggestResult{
					SuggestedPrice: ptrFloat(55.0),
					Low:            ptrFloat(44.0),
					High:           ptrFloat(68.0),
					ModelVersion:   ptrStr("ridge-v1.0.0"),
					MLStatus:       "ok",
				},
			}
			svc := NewListingService(newStubRepo(), ml)
			res, err := svc.Suggest(context.Background(), tc.input)
			if tc.wantValErr {
				var valErr ErrValidation
				if !errors.As(err, &valErr) {
					t.Fatalf("expected ErrValidation, got %v", err)
				}
				return
			}
			if err != nil {
				t.Fatalf("unexpected error: %v", err)
			}
			if res.MLStatus != tc.wantStatus {
				t.Fatalf("expected ml_status=%s, got %s", tc.wantStatus, res.MLStatus)
			}
		})
	}
}

func TestListListingsAndDetailAndHealthz(t *testing.T) {
	repo := newStubRepo()
	repo.listItems = []model.Listing{{ID: 10, Title: "Switch OLED", CategoryID: 1}}
	svc := NewListingService(repo, &stubML{health: model.MLHealth{Status: "ok", BreakerState: "closed"}})

	// Invalid min > max
	_, err := svc.ListListings(context.Background(), model.ListingFilter{
		MinPriceCents: ptrInt64(5000),
		MaxPriceCents: ptrInt64(1000),
	})
	if err == nil {
		t.Fatal("expected error when min > max")
	}

	page, err := svc.ListListings(context.Background(), model.ListingFilter{Limit: 10})
	if err != nil || len(page.Items) != 1 || len(page.Categories) != 2 {
		t.Fatalf("unexpected list result: err=%v page=%+v", err, page)
	}

	// Create 2 items in same category to verify Similar list
	created1, _ := svc.CreateListing(context.Background(), model.CreateListingInput{
		Title: "Item One", PriceCents: 1000, Condition: 2, CategoryID: 1,
	})
	created2, _ := svc.CreateListing(context.Background(), model.CreateListingInput{
		Title: "Item Two", PriceCents: 2000, Condition: 2, CategoryID: 1,
	})
	detail, err := svc.GetListingDetail(context.Background(), created1.ID)
	if err != nil {
		t.Fatalf("unexpected detail error: %v", err)
	}
	if len(detail.Similar) != 1 || detail.Similar[0].ID != created2.ID {
		t.Fatalf("expected Item Two in similar items, got %+v", detail.Similar)
	}

	hz := svc.Healthz(context.Background())
	if hz.Status != "ok" || hz.DB.Status != "ok" || hz.ML.Status != "ok" {
		t.Fatalf("expected healthy healthz, got %+v", hz)
	}

	repo.pingErr = errors.New("db down")
	hzDown := svc.Healthz(context.Background())
	if hzDown.Status != "degraded" || hzDown.DB.Status != "down" {
		t.Fatalf("expected degraded healthz when DB down, got %+v", hzDown)
	}
}
