package handler

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"math"
	"net/http"
	"strconv"
	"strings"

	"github.com/go-chi/chi/v5"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promhttp"
	"github.com/s-md-azhar/circulate/api/internal/metrics"
	"github.com/s-md-azhar/circulate/api/internal/middleware"
	"github.com/s-md-azhar/circulate/api/internal/model"
	"github.com/s-md-azhar/circulate/api/internal/repository"
	"github.com/s-md-azhar/circulate/api/internal/service"
)

// Service defines application use-cases required by HTTP handlers.
type Service interface {
	ListListings(ctx context.Context, filter model.ListingFilter) (model.ListingPage, error)
	GetListingDetail(ctx context.Context, id int64) (model.ListingDetail, error)
	CreateListing(ctx context.Context, input model.CreateListingInput) (model.CreateListingResult, error)
	Suggest(ctx context.Context, input model.SuggestInput) (model.SuggestResult, error)
	Healthz(ctx context.Context) model.HealthStatus
}

// Handler wires HTTP endpoints for Circulate API.
type Handler struct {
	svc    Service
	logger *slog.Logger
}

// NewRouter builds the configured chi router with middleware and Prometheus metrics.
func NewRouter(svc Service, logger *slog.Logger, m *metrics.Metrics, reg prometheus.Gatherer, allowedOrigins []string) http.Handler {
	h := &Handler{svc: svc, logger: logger}

	r := chi.NewRouter()
	r.Use(middleware.RequestID)
	r.Use(middleware.Recoverer(logger))
	r.Use(middleware.CORS(allowedOrigins))
	r.Use(middleware.LoggerAndMetrics(logger, m))

	r.Get("/healthz", h.Healthz)
	r.Handle("/metrics", promhttp.HandlerFor(reg, promhttp.HandlerOpts{}))

	r.Get("/listings", h.ListListings)
	r.Post("/listings", h.CreateListing)
	r.Get("/listings/{id}", h.GetListing)
	r.Post("/suggest", h.Suggest)

	return r
}

// ListListings handles GET /listings with query, category, min/max USD filters, and keyset cursor.
func (h *Handler) ListListings(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	filter := model.ListingFilter{
		Query:    q.Get("q"),
		Category: q.Get("category"),
		Cursor:   q.Get("cursor"),
		Limit:    24,
	}

	if rawLimit := strings.TrimSpace(q.Get("limit")); rawLimit != "" {
		parsed, err := strconv.Atoi(rawLimit)
		if err != nil || parsed <= 0 {
			writeError(w, http.StatusBadRequest, "limit must be a positive integer")
			return
		}
		if parsed > 60 {
			parsed = 60
		}
		filter.Limit = parsed
	}

	if rawMin := strings.TrimSpace(q.Get("min")); rawMin != "" {
		cents, err := parseDollarsToCents(rawMin)
		if err != nil {
			writeError(w, http.StatusBadRequest, "invalid min price")
			return
		}
		filter.MinPriceCents = &cents
	}

	if rawMax := strings.TrimSpace(q.Get("max")); rawMax != "" {
		cents, err := parseDollarsToCents(rawMax)
		if err != nil {
			writeError(w, http.StatusBadRequest, "invalid max price")
			return
		}
		filter.MaxPriceCents = &cents
	}

	page, err := h.svc.ListListings(r.Context(), filter)
	if err != nil {
		h.handleServiceError(w, err)
		return
	}
	writeJSON(w, http.StatusOK, page)
}

// GetListing handles GET /listings/{id}.
func (h *Handler) GetListing(w http.ResponseWriter, r *http.Request) {
	idStr := chi.URLParam(r, "id")
	id, err := strconv.ParseInt(idStr, 10, 64)
	if err != nil || id <= 0 {
		writeError(w, http.StatusBadRequest, "invalid listing id")
		return
	}

	detail, err := h.svc.GetListingDetail(r.Context(), id)
	if err != nil {
		h.handleServiceError(w, err)
		return
	}
	writeJSON(w, http.StatusOK, detail)
}

// CreateListing handles POST /listings.
func (h *Handler) CreateListing(w http.ResponseWriter, r *http.Request) {
	var input model.CreateListingInput
	if err := decodeJSON(r, &input); err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}

	res, err := h.svc.CreateListing(r.Context(), input)
	if err != nil {
		h.handleServiceError(w, err)
		return
	}
	writeJSON(w, http.StatusCreated, res)
}

// Suggest handles POST /suggest by proxying to the ML pricing service with circuit breaking.
func (h *Handler) Suggest(w http.ResponseWriter, r *http.Request) {
	var input model.SuggestInput
	if err := decodeJSON(r, &input); err != nil {
		writeError(w, http.StatusBadRequest, err.Error())
		return
	}

	res, err := h.svc.Suggest(r.Context(), input)
	if err != nil {
		h.handleServiceError(w, err)
		return
	}
	writeJSON(w, http.StatusOK, res)
}

// Healthz handles GET /healthz.
func (h *Handler) Healthz(w http.ResponseWriter, r *http.Request) {
	status := h.svc.Healthz(r.Context())
	code := http.StatusOK
	if status.DB.Status != "ok" {
		code = http.StatusServiceUnavailable
	}
	writeJSON(w, code, status)
}

func (h *Handler) handleServiceError(w http.ResponseWriter, err error) {
	var valErr service.ErrValidation
	switch {
	case errors.As(err, &valErr):
		writeError(w, http.StatusBadRequest, valErr.Message)
	case errors.Is(err, repository.ErrInvalidCursor):
		writeError(w, http.StatusBadRequest, "invalid cursor")
	case errors.Is(err, repository.ErrNotFound):
		writeError(w, http.StatusNotFound, "listing not found")
	default:
		if h.logger != nil {
			h.logger.Error("internal error", slog.String("error", err.Error()))
		}
		writeError(w, http.StatusInternalServerError, "internal server error")
	}
}

func decodeJSON(r *http.Request, dst any) error {
	dec := json.NewDecoder(io.LimitReader(r.Body, 1<<20))
	dec.DisallowUnknownFields()
	if err := dec.Decode(dst); err != nil {
		return errors.New("invalid JSON request body")
	}
	return nil
}

func parseDollarsToCents(raw string) (int64, error) {
	val, err := strconv.ParseFloat(raw, 64)
	if err != nil || math.IsNaN(val) || math.IsInf(val, 0) {
		return 0, errors.New("invalid numeric price")
	}
	return int64(math.Round(val * 100)), nil
}

func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"error": msg})
}

func writeJSON(w http.ResponseWriter, status int, payload any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(payload)
}
