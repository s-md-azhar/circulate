package metrics

import (
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promauto"
)

// Metrics exposes Prometheus counters, histograms, and gauges for the Go API.
type Metrics struct {
	HTTPRequestsTotal   *prometheus.CounterVec
	HTTPRequestDuration *prometheus.HistogramVec
	MLCallDuration      *prometheus.HistogramVec
	MLFailuresTotal     *prometheus.CounterVec
	MLCircuitState      prometheus.Gauge
}

// New registers and returns Prometheus metrics using the provided registerer.
func New(reg prometheus.Registerer) *Metrics {
	factory := promauto.With(reg)
	return &Metrics{
		HTTPRequestsTotal: factory.NewCounterVec(
			prometheus.CounterOpts{
				Name: "http_requests_total",
				Help: "Total HTTP requests processed by route and status code.",
			},
			[]string{"method", "route", "status"},
		),
		HTTPRequestDuration: factory.NewHistogramVec(
			prometheus.HistogramOpts{
				Name:    "http_request_duration_seconds",
				Help:    "HTTP request latency distribution in seconds.",
				Buckets: []float64{0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5},
			},
			[]string{"method", "route"},
		),
		MLCallDuration: factory.NewHistogramVec(
			prometheus.HistogramOpts{
				Name:    "ml_client_call_duration_seconds",
				Help:    "Latency of outbound calls from Go API to ML service.",
				Buckets: []float64{0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0},
			},
			[]string{"outcome"},
		),
		MLFailuresTotal: factory.NewCounterVec(
			prometheus.CounterOpts{
				Name: "ml_client_failures_total",
				Help: "Total outbound ML call failures partitioned by reason.",
			},
			[]string{"reason"},
		),
		MLCircuitState: factory.NewGauge(
			prometheus.GaugeOpts{
				Name: "ml_circuit_breaker_state",
				Help: "Current ML circuit breaker state (0=closed, 1=half-open, 2=open).",
			},
		),
	}
}
