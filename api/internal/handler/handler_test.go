package handler

import (
	"bytes"
	"context"
	"encoding/json"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/s-md-azhar/circulate/api/internal/metrics"
	"github.com/s-md-azhar/circulate/api/internal/model"
	"github.com/s-md-azhar/circulate/api/internal/repository"
	"github.com/s-md-azhar/circulate/api/internal/service"
)

type mockService struct {
	healthStatus model.HealthStatus
	page         model.ListingPage
	detail       model.ListingDetail
	createRes    model.CreateListingResult
	suggestRes   model.SuggestResult
	err          error
}

func (m *mockService) ListListings(_ context.Context, _ model.ListingFilter) (model.ListingPage, error) {
	return m.page, m.err
}

func (m *mockService) GetListingDetail(_ context.Context, _ int64) (model.ListingDetail, error) {
	return m.detail, m.err
}

func (m *mockService) CreateListing(_ context.Context, _ model.CreateListingInput) (model.CreateListingResult, error) {
	return m.createRes, m.err
}

func (m *mockService) Suggest(_ context.Context, _ model.SuggestInput) (model.SuggestResult, error) {
	return m.suggestRes, m.err
}

func (m *mockService) Healthz(_ context.Context) model.HealthStatus {
	return m.healthStatus
}

func newTestRouter(svc Service) http.Handler {
	reg := prometheus.NewRegistry()
	m := metrics.New(reg)
	logger := slog.New(slog.NewJSONHandler(&bytes.Buffer{}, nil))
	return NewRouter(svc, logger, m, reg, []string{"http://localhost:3000"})
}

func TestHandlerEndpoints(t *testing.T) {
	price := 45.5
	svc := &mockService{
		page: model.ListingPage{
			Items: []model.Listing{{ID: 1, Title: "Keyboard", PriceCents: 5200, CreatedAt: time.Now().UTC()}},
		},
		detail: model.ListingDetail{
			Listing: model.Listing{ID: 1, Title: "Keyboard", PriceCents: 5200},
		},
		createRes: model.CreateListingResult{
			Listing:        model.Listing{ID: 2, Title: "Mouse", PriceCents: 3500},
			SuggestedPrice: &price,
			MLStatus:       "ok",
		},
		suggestRes: model.SuggestResult{
			SuggestedPrice: &price,
			MLStatus:       "ok",
		},
	}
	svc.healthStatus.Status = "ok"
	svc.healthStatus.API.Status = "ok"
	svc.healthStatus.DB.Status = "ok"
	svc.healthStatus.ML.Status = "ok"

	router := newTestRouter(svc)

	// GET /listings
	req := httptest.NewRequest(http.MethodGet, "/listings?q=key&min=10&max=100&limit=12", nil)
	req.Header.Set("Origin", "http://localhost:3000")
	rec := httptest.NewRecorder()
	router.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK {
		t.Fatalf("GET /listings expected 200, got %d: %s", rec.Code, rec.Body.String())
	}
	if rec.Header().Get("Access-Control-Allow-Origin") != "http://localhost:3000" {
		t.Fatal("expected CORS header to match allowed origin")
	}
	if rec.Header().Get("X-Request-Id") == "" {
		t.Fatal("expected X-Request-Id header")
	}

	// GET /listings invalid min
	recBadMin := httptest.NewRecorder()
	router.ServeHTTP(recBadMin, httptest.NewRequest(http.MethodGet, "/listings?min=abc", nil))
	if recBadMin.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 on invalid min, got %d", recBadMin.Code)
	}

	// POST /listings
	body := `{"title":"Mouse","price_cents":3500,"condition":2,"category_id":4}`
	recCreate := httptest.NewRecorder()
	router.ServeHTTP(recCreate, httptest.NewRequest(http.MethodPost, "/listings", strings.NewReader(body)))
	if recCreate.Code != http.StatusCreated {
		t.Fatalf("POST /listings expected 201, got %d: %s", recCreate.Code, recCreate.Body.String())
	}

	// POST /listings unknown field rejected
	recBadJSON := httptest.NewRecorder()
	router.ServeHTTP(recBadJSON, httptest.NewRequest(http.MethodPost, "/listings", strings.NewReader(`{"unknown":1}`)))
	if recBadJSON.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 on unknown field, got %d", recBadJSON.Code)
	}

	// POST /suggest
	recSuggest := httptest.NewRecorder()
	router.ServeHTTP(recSuggest, httptest.NewRequest(http.MethodPost, "/suggest", strings.NewReader(`{"name":"Mouse"}`)))
	if recSuggest.Code != http.StatusOK {
		t.Fatalf("POST /suggest expected 200, got %d", recSuggest.Code)
	}

	// GET /listings/{id}
	recDetail := httptest.NewRecorder()
	router.ServeHTTP(recDetail, httptest.NewRequest(http.MethodGet, "/listings/1", nil))
	if recDetail.Code != http.StatusOK {
		t.Fatalf("GET /listings/1 expected 200, got %d", recDetail.Code)
	}

	// GET /healthz
	recHealth := httptest.NewRecorder()
	router.ServeHTTP(recHealth, httptest.NewRequest(http.MethodGet, "/healthz", nil))
	if recHealth.Code != http.StatusOK {
		t.Fatalf("GET /healthz expected 200, got %d", recHealth.Code)
	}

	// GET /metrics
	recMetrics := httptest.NewRecorder()
	router.ServeHTTP(recMetrics, httptest.NewRequest(http.MethodGet, "/metrics", nil))
	if recMetrics.Code != http.StatusOK || !strings.Contains(recMetrics.Body.String(), "http_requests_total") {
		t.Fatalf("GET /metrics failed: status=%d", recMetrics.Code)
	}
}

func TestHandlerErrorMapping(t *testing.T) {
	svc := &mockService{err: repository.ErrNotFound}
	svc.healthStatus.Status = "degraded"
	svc.healthStatus.DB.Status = "down"
	router := newTestRouter(svc)

	rec := httptest.NewRecorder()
	router.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/listings/999", nil))
	if rec.Code != http.StatusNotFound {
		t.Fatalf("expected 404, got %d", rec.Code)
	}

	svc.err = service.ErrValidation{Message: "bad input"}
	recVal := httptest.NewRecorder()
	router.ServeHTTP(recVal, httptest.NewRequest(http.MethodGet, "/listings", nil))
	if recVal.Code != http.StatusBadRequest {
		t.Fatalf("expected 400, got %d", recVal.Code)
	}
	var errPayload map[string]string
	_ = json.NewDecoder(recVal.Body).Decode(&errPayload)
	if errPayload["error"] != "bad input" {
		t.Fatalf("unexpected error body: %v", errPayload)
	}

	recHealth := httptest.NewRecorder()
	router.ServeHTTP(recHealth, httptest.NewRequest(http.MethodGet, "/healthz", nil))
	if recHealth.Code != http.StatusServiceUnavailable {
		t.Fatalf("expected 503 when db down, got %d", recHealth.Code)
	}
}
