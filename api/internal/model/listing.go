package model

import "time"

// Category represents a marketplace item category.
type Category struct {
	ID   int    `json:"id"`
	Name string `json:"name"`
	Slug string `json:"slug"`
}

// Listing represents a marketplace listing stored in PostgreSQL.
type Listing struct {
	ID                   int64     `json:"id"`
	Title                string    `json:"title"`
	Description          string    `json:"description"`
	PriceCents           int64     `json:"price_cents"`
	Condition            int       `json:"condition"`
	Brand                string    `json:"brand"`
	CategoryID           int       `json:"category_id"`
	CategoryName         string    `json:"category_name"`
	CategorySlug         string    `json:"category_slug"`
	ShippingPaidBySeller bool      `json:"shipping_paid_by_seller"`
	SuggestedPriceCents  *int64    `json:"suggested_price_cents"`
	ImageURL             string    `json:"image_url"`
	CreatedAt            time.Time `json:"created_at"`
}

// ListingFilter defines search, filter, and keyset pagination options.
type ListingFilter struct {
	Query         string
	Category      string
	MinPriceCents *int64
	MaxPriceCents *int64
	Cursor        string
	Limit         int
}

// ListingPage represents a keyset-paginated slice of listings.
type ListingPage struct {
	Items      []Listing  `json:"items"`
	NextCursor *string    `json:"next_cursor"`
	Categories []Category `json:"categories"`
}

// ListingDetail includes the requested listing and same-category recommendations.
type ListingDetail struct {
	Listing
	Similar []Listing `json:"similar"`
}

// CreateListingInput is the validated payload for POST /listings.
type CreateListingInput struct {
	Title                string `json:"title"`
	Description          string `json:"description"`
	PriceCents           int64  `json:"price_cents"`
	Condition            int    `json:"condition"`
	Brand                string `json:"brand"`
	CategoryID           int    `json:"category_id"`
	CategorySlug         string `json:"category_slug,omitempty"`
	ShippingPaidBySeller bool   `json:"shipping_paid_by_seller"`
	ImageURL             string `json:"image_url"`
}

// CreateListingResult returns the persisted listing plus ML availability status.
type CreateListingResult struct {
	Listing
	SuggestedPrice *float64 `json:"suggested_price"`
	MLStatus       string   `json:"ml_status"`
}

// SuggestInput is the request payload for POST /suggest.
type SuggestInput struct {
	Name            string `json:"name"`
	ItemDescription string `json:"item_description"`
	CategoryName    string `json:"category_name"`
	CategoryID      int    `json:"category_id,omitempty"`
	BrandName       string `json:"brand_name"`
	ItemConditionID int    `json:"item_condition_id"`
	Shipping        int    `json:"shipping"`
}

// SuggestResult is the response payload from POST /suggest.
type SuggestResult struct {
	SuggestedPrice *float64 `json:"suggested_price"`
	Low            *float64 `json:"low"`
	High           *float64 `json:"high"`
	ModelVersion   *string  `json:"model_version"`
	MLStatus       string   `json:"ml_status"`
}

// DBHealth reports PostgreSQL connectivity and ping latency.
type DBHealth struct {
	Status    string  `json:"status"`
	LatencyMS float64 `json:"latency_ms"`
}

// MLHealth reports ML service health, breaker state, and active model metadata.
type MLHealth struct {
	Status              string   `json:"status"`
	LatencyMS           float64  `json:"latency_ms"`
	BreakerState        string   `json:"breaker_state"`
	ConsecutiveFailures int      `json:"consecutive_failures"`
	ModelVersion        *string  `json:"model_version,omitempty"`
	RMSLE               *float64 `json:"rmsle,omitempty"`
	DataSource          *string  `json:"data_source,omitempty"`
	TrainedAt           *string  `json:"trained_at,omitempty"`
	TrainingRows        *int     `json:"training_rows,omitempty"`
	FeatureCount        *int     `json:"feature_count,omitempty"`
}

// HealthStatus is the aggregated response for GET /healthz.
type HealthStatus struct {
	Status string `json:"status"`
	API    struct {
		Status string `json:"status"`
	} `json:"api"`
	DB DBHealth `json:"db"`
	ML MLHealth `json:"ml"`
}
