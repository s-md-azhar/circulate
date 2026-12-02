package mlclient

import (
	"context"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/s-md-azhar/circulate/api/internal/metrics"
	"github.com/s-md-azhar/circulate/api/internal/model"
)

func TestCircuitBreakerTransitions(t *testing.T) {
	now := time.Date(2026, 12, 2, 10, 0, 0, 0, time.UTC)
	cb := NewCircuitBreaker(5, 30*time.Second)
	cb.now = func() time.Time { return now }

	if st, _ := cb.Snapshot(); st != StateClosed {
		t.Fatalf("expected initial state closed, got %s", st)
	}

	// 4 failures keep circuit closed
	for i := 0; i < 4; i++ {
		if !cb.Allow() {
			t.Fatalf("expected Allow=true at failure %d", i)
		}
		cb.RecordFailure()
	}
	if st, fails := cb.Snapshot(); st != StateClosed || fails != 4 {
		t.Fatalf("expected closed with 4 failures, got %s (%d)", st, fails)
	}

	// 5th failure opens circuit
	cb.RecordFailure()
	if st, _ := cb.Snapshot(); st != StateOpen {
		t.Fatalf("expected open after 5 failures, got %s", st)
	}
	if cb.Allow() {
		t.Fatal("expected Allow=false while open before 30s")
	}

	// Advance 29s: still open
	now = now.Add(29 * time.Second)
	if cb.Allow() {
		t.Fatal("expected Allow=false at 29s")
	}

	// Advance past 30s: half-open allows exactly 1 probe
	now = now.Add(2 * time.Second)
	if !cb.Allow() {
		t.Fatal("expected half-open probe Allow=true after 30s")
	}
	if cb.Allow() {
		t.Fatal("expected concurrent second probe while half-open to be rejected")
	}

	// Failed probe reopens circuit
	cb.RecordFailure()
	if st, _ := cb.Snapshot(); st != StateOpen {
		t.Fatalf("expected open after failed half-open probe, got %s", st)
	}

	// Wait 30s again and succeed -> closed
	now = now.Add(31 * time.Second)
	if !cb.Allow() {
		t.Fatal("expected Allow=true on second half-open probe")
	}
	cb.RecordSuccess()
	if st, fails := cb.Snapshot(); st != StateClosed || fails != 0 {
		t.Fatalf("expected closed with 0 failures after success, got %s (%d)", st, fails)
	}
}

func TestClientTimeoutAndBreakerOpen(t *testing.T) {
	var hits atomic.Int32
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits.Add(1)
		if r.URL.Path == "/predict" {
			time.Sleep(120 * time.Millisecond)
			w.Header().Set("Content-Type", "application/json")
			_, _ = w.Write([]byte(`{"suggested_price":42.5,"low":35.0,"high":50.0,"model_version":"v1"}`))
			return
		}
		if r.URL.Path == "/health" {
			w.WriteHeader(http.StatusOK)
			return
		}
		w.WriteHeader(http.StatusNotFound)
	}))
	defer srv.Close()

	reg := prometheus.NewRegistry()
	m := metrics.New(reg)
	client := NewClient(srv.URL, 40*time.Millisecond, m)

	for i := 0; i < 5; i++ {
		res, err := client.Predict(context.Background(), model.SuggestInput{Name: "Test Item"})
		if err == nil {
			t.Fatalf("expected timeout error on attempt %d", i+1)
		}
		if res.MLStatus != "degraded" {
			t.Fatalf("expected degraded status, got %s", res.MLStatus)
		}
	}

	// 6th call should short-circuit without hitting server
	beforeHits := hits.Load()
	_, err := client.Predict(context.Background(), model.SuggestInput{Name: "Test Item"})
	if err != ErrBreakerOpen {
		t.Fatalf("expected ErrBreakerOpen, got %v", err)
	}
	if hits.Load() != beforeHits {
		t.Fatalf("expected no network hit when breaker is open; hits=%d before=%d", hits.Load(), beforeHits)
	}
}
