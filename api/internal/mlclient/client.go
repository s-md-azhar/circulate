package mlclient

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"sync"
	"time"

	"github.com/s-md-azhar/circulate/api/internal/metrics"
	"github.com/s-md-azhar/circulate/api/internal/model"
)

var (
	// ErrBreakerOpen indicates outbound calls are temporarily short-circuited.
	ErrBreakerOpen = errors.New("ml circuit breaker open")
)

// Client calls the Python FastAPI ML pricing microservice with timeout and circuit breaker.
type Client struct {
	baseURL    string
	httpClient *http.Client
	timeout    time.Duration
	breaker    *CircuitBreaker
	metrics    *metrics.Metrics

	infoMu     sync.RWMutex
	cachedInfo *modelInfoPayload
}

type predictPayload struct {
	Name            string `json:"name"`
	ItemDescription string `json:"item_description"`
	CategoryName    string `json:"category_name"`
	BrandName       string `json:"brand_name"`
	ItemConditionID int    `json:"item_condition_id"`
	Shipping        int    `json:"shipping"`
}

type predictResponse struct {
	SuggestedPrice float64 `json:"suggested_price"`
	Low            float64 `json:"low"`
	High           float64 `json:"high"`
	ModelVersion   string  `json:"model_version"`
}

type modelInfoPayload struct {
	Version      string  `json:"version"`
	TrainedAt    string  `json:"trained_at"`
	RMSLE        float64 `json:"rmsle"`
	TrainingRows int     `json:"training_rows"`
	FeatureCount int     `json:"feature_count"`
	DataSource   string  `json:"data_source"`
}

// NewClient constructs an ML HTTP client guarded by a 5-failure / 30s circuit breaker.
func NewClient(baseURL string, timeout time.Duration, m *metrics.Metrics) *Client {
	if timeout <= 0 {
		timeout = 500 * time.Millisecond
	}
	breaker := NewCircuitBreaker(5, 30*time.Second)
	if m != nil {
		m.MLCircuitState.Set(float64(StateClosed))
	}
	return &Client{
		baseURL:    baseURL,
		httpClient: &http.Client{Timeout: timeout},
		timeout:    timeout,
		breaker:    breaker,
		metrics:    m,
	}
}

// Predict requests a price suggestion from the ML service within the configured timeout.
func (c *Client) Predict(ctx context.Context, input model.SuggestInput) (model.SuggestResult, error) {
	if !c.breaker.Allow() {
		c.recordBreakerMetric()
		if c.metrics != nil {
			c.metrics.MLCallDuration.WithLabelValues("short_circuit").Observe(0)
			c.metrics.MLFailuresTotal.WithLabelValues("breaker_open").Inc()
		}
		return model.SuggestResult{MLStatus: "degraded"}, ErrBreakerOpen
	}

	started := time.Now()
	reqCtx, cancel := context.WithTimeout(ctx, c.timeout)
	defer cancel()

	bodyBytes, err := json.Marshal(predictPayload{
		Name:            input.Name,
		ItemDescription: input.ItemDescription,
		CategoryName:    input.CategoryName,
		BrandName:       input.BrandName,
		ItemConditionID: input.ItemConditionID,
		Shipping:        input.Shipping,
	})
	if err != nil {
		return model.SuggestResult{MLStatus: "degraded"}, fmt.Errorf("marshal predict request: %w", err)
	}

	req, err := http.NewRequestWithContext(reqCtx, http.MethodPost, c.baseURL+"/predict", bytes.NewReader(bodyBytes))
	if err != nil {
		return model.SuggestResult{MLStatus: "degraded"}, fmt.Errorf("build predict request: %w", err)
	}
	req.Header.Set("Content-Type", "application/json")

	resp, err := c.httpClient.Do(req)
	elapsed := time.Since(started).Seconds()
	if err != nil {
		c.breaker.RecordFailure()
		c.recordBreakerMetric()
		reason := "network"
		if errors.Is(err, context.DeadlineExceeded) || reqCtx.Err() == context.DeadlineExceeded {
			reason = "timeout"
		}
		if c.metrics != nil {
			c.metrics.MLCallDuration.WithLabelValues(reason).Observe(elapsed)
			c.metrics.MLFailuresTotal.WithLabelValues(reason).Inc()
		}
		return model.SuggestResult{MLStatus: "degraded"}, err
	}
	defer func() { _ = resp.Body.Close() }()

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		c.breaker.RecordFailure()
		c.recordBreakerMetric()
		if c.metrics != nil {
			c.metrics.MLCallDuration.WithLabelValues("error").Observe(elapsed)
			c.metrics.MLFailuresTotal.WithLabelValues("http_status").Inc()
		}
		return model.SuggestResult{MLStatus: "degraded"}, fmt.Errorf("ml returned status %d", resp.StatusCode)
	}

	var decoded predictResponse
	if err := json.NewDecoder(resp.Body).Decode(&decoded); err != nil {
		c.breaker.RecordFailure()
		c.recordBreakerMetric()
		if c.metrics != nil {
			c.metrics.MLCallDuration.WithLabelValues("error").Observe(elapsed)
			c.metrics.MLFailuresTotal.WithLabelValues("decode").Inc()
		}
		return model.SuggestResult{MLStatus: "degraded"}, fmt.Errorf("decode ml response: %w", err)
	}

	c.breaker.RecordSuccess()
	c.recordBreakerMetric()
	if c.metrics != nil {
		c.metrics.MLCallDuration.WithLabelValues("ok").Observe(elapsed)
	}

	sp := decoded.SuggestedPrice
	low := decoded.Low
	high := decoded.High
	ver := decoded.ModelVersion
	return model.SuggestResult{
		SuggestedPrice: &sp,
		Low:            &low,
		High:           &high,
		ModelVersion:   &ver,
		MLStatus:       "ok",
	}, nil
}

// HealthCheck probes /health and /model-info without mutating the /predict circuit breaker.
func (c *Client) HealthCheck(ctx context.Context) model.MLHealth {
	state, failures := c.breaker.Snapshot()
	health := model.MLHealth{
		Status:              "degraded",
		BreakerState:        state.String(),
		ConsecutiveFailures: failures,
	}

	reqCtx, cancel := context.WithTimeout(ctx, c.timeout)
	defer cancel()

	started := time.Now()
	req, err := http.NewRequestWithContext(reqCtx, http.MethodGet, c.baseURL+"/health", nil)
	if err == nil {
		if resp, doErr := c.httpClient.Do(req); doErr == nil {
			_ = resp.Body.Close()
			health.LatencyMS = float64(time.Since(started).Microseconds()) / 1000.0
			if resp.StatusCode == http.StatusOK {
				health.Status = "ok"
			}
		}
	}

	if health.Status == "ok" {
		if info := c.fetchModelInfo(ctx); info != nil {
			v := info.Version
			r := info.RMSLE
			ds := info.DataSource
			ta := info.TrainedAt
			tr := info.TrainingRows
			fc := info.FeatureCount
			health.ModelVersion = &v
			health.RMSLE = &r
			health.DataSource = &ds
			health.TrainedAt = &ta
			health.TrainingRows = &tr
			health.FeatureCount = &fc
		}
	} else if cached := c.getCachedInfo(); cached != nil {
		v := cached.Version
		r := cached.RMSLE
		ds := cached.DataSource
		ta := cached.TrainedAt
		tr := cached.TrainingRows
		fc := cached.FeatureCount
		health.ModelVersion = &v
		health.RMSLE = &r
		health.DataSource = &ds
		health.TrainedAt = &ta
		health.TrainingRows = &tr
		health.FeatureCount = &fc
	}

	return health
}

func (c *Client) fetchModelInfo(ctx context.Context) *modelInfoPayload {
	reqCtx, cancel := context.WithTimeout(ctx, c.timeout)
	defer cancel()
	req, err := http.NewRequestWithContext(reqCtx, http.MethodGet, c.baseURL+"/model-info", nil)
	if err != nil {
		return c.getCachedInfo()
	}
	resp, err := c.httpClient.Do(req)
	if err != nil {
		return c.getCachedInfo()
	}
	defer func() { _ = resp.Body.Close() }()
	if resp.StatusCode != http.StatusOK {
		return c.getCachedInfo()
	}
	var payload modelInfoPayload
	if err := json.NewDecoder(resp.Body).Decode(&payload); err != nil {
		return c.getCachedInfo()
	}
	c.infoMu.Lock()
	c.cachedInfo = &payload
	c.infoMu.Unlock()
	return &payload
}

func (c *Client) getCachedInfo() *modelInfoPayload {
	c.infoMu.RLock()
	defer c.infoMu.RUnlock()
	return c.cachedInfo
}

func (c *Client) recordBreakerMetric() {
	if c.metrics == nil {
		return
	}
	st, _ := c.breaker.Snapshot()
	c.metrics.MLCircuitState.Set(float64(st))
}
