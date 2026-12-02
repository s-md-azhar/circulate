package service

import (
	"context"
	"errors"
	"fmt"
	"math"
	"strings"
	"time"

	"github.com/s-md-azhar/circulate/api/internal/model"
	"github.com/s-md-azhar/circulate/api/internal/repository"
)

// ErrValidation indicates invalid client input.
type ErrValidation struct {
	Message string
}

func (e ErrValidation) Error() string {
	return e.Message
}

// MLPredictor abstracts the ML suggestion client for service unit testing.
type MLPredictor interface {
	Predict(ctx context.Context, input model.SuggestInput) (model.SuggestResult, error)
	HealthCheck(ctx context.Context) model.MLHealth
}

// ListingService coordinates marketplace business logic, validation, and ML fallbacks.
type ListingService struct {
	repo repository.ListingRepository
	ml   MLPredictor
}

// NewListingService constructs a ListingService.
func NewListingService(repo repository.ListingRepository, ml MLPredictor) *ListingService {
	return &ListingService{repo: repo, ml: ml}
}

// ListListings returns filtered, keyset-paginated listings and categories.
func (s *ListingService) ListListings(ctx context.Context, filter model.ListingFilter) (model.ListingPage, error) {
	if filter.MinPriceCents != nil && *filter.MinPriceCents < 0 {
		return model.ListingPage{}, ErrValidation{Message: "min price must be >= 0"}
	}
	if filter.MaxPriceCents != nil && *filter.MaxPriceCents < 0 {
		return model.ListingPage{}, ErrValidation{Message: "max price must be >= 0"}
	}
	if filter.MinPriceCents != nil && filter.MaxPriceCents != nil && *filter.MinPriceCents > *filter.MaxPriceCents {
		return model.ListingPage{}, ErrValidation{Message: "min price cannot exceed max price"}
	}

	items, nextCursor, err := s.repo.ListListings(ctx, filter)
	if err != nil {
		return model.ListingPage{}, err
	}
	categories, err := s.repo.ListCategories(ctx)
	if err != nil {
		return model.ListingPage{}, err
	}
	return model.ListingPage{
		Items:      items,
		NextCursor: nextCursor,
		Categories: categories,
	}, nil
}

// GetListingDetail returns the requested listing alongside similar items from the same category.
func (s *ListingService) GetListingDetail(ctx context.Context, id int64) (model.ListingDetail, error) {
	if id <= 0 {
		return model.ListingDetail{}, ErrValidation{Message: "listing id must be positive"}
	}
	item, err := s.repo.GetListingByID(ctx, id)
	if err != nil {
		return model.ListingDetail{}, err
	}
	similar, err := s.repo.ListSimilarListings(ctx, item.CategoryID, item.ID, 5)
	if err != nil {
		return model.ListingDetail{}, err
	}
	return model.ListingDetail{
		Listing: item,
		Similar: similar,
	}, nil
}

// CreateListing validates input, fetches a best-effort ML price suggestion (never failing
// listing creation if ML is slow or unavailable), and persists the listing.
func (s *ListingService) CreateListing(ctx context.Context, input model.CreateListingInput) (model.CreateListingResult, error) {
	input.Title = strings.TrimSpace(input.Title)
	input.Description = strings.TrimSpace(input.Description)
	input.Brand = strings.TrimSpace(input.Brand)
	input.ImageURL = strings.TrimSpace(input.ImageURL)

	if len(input.Title) < 2 || len(input.Title) > 160 {
		return model.CreateListingResult{}, ErrValidation{Message: "title must be between 2 and 160 characters"}
	}
	if len(input.Description) > 4000 {
		return model.CreateListingResult{}, ErrValidation{Message: "description must be 4000 characters or fewer"}
	}
	if input.PriceCents <= 0 {
		return model.CreateListingResult{}, ErrValidation{Message: "price_cents must be greater than 0"}
	}
	if input.Condition < 1 || input.Condition > 5 {
		return model.CreateListingResult{}, ErrValidation{Message: "condition must be between 1 and 5"}
	}
	if input.CategoryID <= 0 && strings.TrimSpace(input.CategorySlug) == "" {
		return model.CreateListingResult{}, ErrValidation{Message: "category_id or category_slug is required"}
	}
	if input.Brand == "" {
		input.Brand = "unknown"
	}

	cat, err := s.repo.GetCategory(ctx, input.CategoryID, input.CategorySlug)
	if err != nil {
		if errors.Is(err, repository.ErrNotFound) {
			return model.CreateListingResult{}, ErrValidation{Message: "unknown category"}
		}
		return model.CreateListingResult{}, err
	}
	input.CategoryID = cat.ID

	if input.ImageURL == "" {
		input.ImageURL = fmt.Sprintf("/placeholders/%s-1.png", cat.Slug)
	}

	var suggestedCents *int64
	var suggestedUSD *float64
	mlStatus := "degraded"

	if s.ml != nil {
		shipInt := 0
		if input.ShippingPaidBySeller {
			shipInt = 1
		}
		res, mlErr := s.ml.Predict(ctx, model.SuggestInput{
			Name:            input.Title,
			ItemDescription: input.Description,
			CategoryName:    cat.Name,
			BrandName:       input.Brand,
			ItemConditionID: input.Condition,
			Shipping:        shipInt,
		})
		if mlErr == nil && res.SuggestedPrice != nil && *res.SuggestedPrice > 0 {
			cents := int64(math.Round(*res.SuggestedPrice * 100))
			if cents > 0 {
				suggestedCents = &cents
				sp := *res.SuggestedPrice
				suggestedUSD = &sp
				mlStatus = "ok"
			}
		}
	}

	created, err := s.repo.CreateListing(ctx, input, suggestedCents)
	if err != nil {
		return model.CreateListingResult{}, err
	}

	return model.CreateListingResult{
		Listing:        created,
		SuggestedPrice: suggestedUSD,
		MLStatus:       mlStatus,
	}, nil
}

// Suggest proxies a pricing request to the ML service with graceful degradation.
func (s *ListingService) Suggest(ctx context.Context, input model.SuggestInput) (model.SuggestResult, error) {
	input.Name = strings.TrimSpace(input.Name)
	input.ItemDescription = strings.TrimSpace(input.ItemDescription)
	input.CategoryName = strings.TrimSpace(input.CategoryName)
	input.BrandName = strings.TrimSpace(input.BrandName)

	if len(input.Name) < 2 || len(input.Name) > 200 {
		return model.SuggestResult{}, ErrValidation{Message: "name must be between 2 and 200 characters"}
	}
	if input.ItemConditionID == 0 {
		input.ItemConditionID = 3
	}
	if input.ItemConditionID < 1 || input.ItemConditionID > 5 {
		return model.SuggestResult{}, ErrValidation{Message: "item_condition_id must be between 1 and 5"}
	}
	if input.Shipping != 0 && input.Shipping != 1 {
		return model.SuggestResult{}, ErrValidation{Message: "shipping must be 0 or 1"}
	}
	if input.BrandName == "" {
		input.BrandName = "unknown"
	}
	if input.CategoryName == "" && input.CategoryID > 0 {
		if cat, err := s.repo.GetCategory(ctx, input.CategoryID, ""); err == nil {
			input.CategoryName = cat.Name
		}
	}

	if s.ml == nil {
		return model.SuggestResult{MLStatus: "degraded"}, nil
	}

	res, err := s.ml.Predict(ctx, input)
	if err != nil {
		return model.SuggestResult{MLStatus: "degraded"}, nil
	}
	return res, nil
}

// Healthz checks database connectivity and ML service status/metadata.
func (s *ListingService) Healthz(ctx context.Context) model.HealthStatus {
	var out model.HealthStatus
	out.API.Status = "ok"

	dbCtx, dbCancel := context.WithTimeout(ctx, 1*time.Second)
	defer dbCancel()
	started := time.Now()
	if err := s.repo.Ping(dbCtx); err != nil {
		out.DB.Status = "down"
	} else {
		out.DB.Status = "ok"
	}
	out.DB.LatencyMS = float64(time.Since(started).Microseconds()) / 1000.0

	if s.ml != nil {
		out.ML = s.ml.HealthCheck(ctx)
	} else {
		out.ML = model.MLHealth{Status: "degraded", BreakerState: "closed"}
	}

	if out.DB.Status != "ok" {
		out.Status = "degraded"
	} else if out.ML.Status != "ok" {
		out.Status = "degraded"
	} else {
		out.Status = "ok"
	}
	return out
}
