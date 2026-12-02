"use client";

import React, { useCallback, useEffect, useState } from "react";
import { fetchHealthz } from "@/lib/api";
import type { HealthStatus } from "@/lib/types";

function StatusBadge({ status }: { status: string }) {
  const normalized = status.toLowerCase();
  const classes =
    normalized === "ok" || normalized === "closed"
      ? "border-[#BEE8D1] bg-[#EDF9F2] text-[#116B3E]"
      : normalized === "half-open" || normalized === "degraded"
      ? "border-[#F7DCA1] bg-[#FFF9EB] text-[#8A5A00]"
      : "border-[#FFD1D4] bg-[#FFF5F5] text-[#B41822]";

  return (
    <span
      className={`inline-flex items-center rounded-control border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${classes}`}
    >
      {status}
    </span>
  );
}

export default function StatusPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [wakingUp, setWakingUp] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<string>("");

  const refresh = useCallback(async () => {
    setWakingUp(false);
    setError(null);
    try {
      const data = await fetchHealthz(() => setWakingUp(true));
      setHealth(data);
      setLastChecked(new Date().toLocaleTimeString());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to reach Go API /healthz");
    } finally {
      setLoading(false);
      setWakingUp(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const id = setInterval(() => {
      void refresh();
    }, 10_000);
    return () => clearInterval(id);
  }, [refresh]);

  const isSynthetic =
    health?.ml.data_source?.toLowerCase().includes("synthetic") ?? false;

  return (
    <div className="mx-auto max-w-4xl px-3 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-4">
        <div>
          <h1 className="text-[20px] font-bold tracking-tight text-ink-strong">
            System health & ML telemetry
          </h1>
          <p className="mt-0.5 text-[13px] text-ink-secondary">
            Live dependency probe auto-refreshed every 10 seconds.
            {lastChecked ? ` Last checked at ${lastChecked}.` : ""}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void refresh()}
          className="h-9 rounded-control border border-line bg-white px-3.5 text-[13px] font-semibold text-ink-strong hover:bg-surface-muted"
        >
          Refresh now
        </button>
      </div>

      {wakingUp && (
        <div
          role="status"
          className="mt-4 rounded-control border border-[#B8E6FA] bg-[#F2FAFE] px-3.5 py-2.5 text-[13px] text-[#0B5D80]"
        >
          Waking up the server (free tier)... Checking service readiness.
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-control border border-[#FFD1D4] bg-[#FFF5F5] px-4 py-3 text-[13px] text-[#B41822]"
        >
          {error}
        </div>
      )}

      {loading && !health ? (
        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-28 animate-pulse rounded-card border border-line bg-surface-muted" />
          ))}
        </div>
      ) : (
        health && (
          <div className="mt-5 space-y-5">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="rounded-card border border-line bg-white p-4">
                <div className="flex items-center justify-between">
                  <span className="text-[13px] font-semibold text-ink-strong">Go API</span>
                  <StatusBadge status={health.api.status} />
                </div>
                <p className="mt-3 text-[12px] text-ink-secondary">
                  chi + pgxpool + 500ms ML timeout guard
                </p>
              </div>

              <div className="rounded-card border border-line bg-white p-4">
                <div className="flex items-center justify-between">
                  <span className="text-[13px] font-semibold text-ink-strong">PostgreSQL</span>
                  <StatusBadge status={health.db.status} />
                </div>
                <div className="tabular-nums mt-3 text-[20px] font-bold text-ink-strong">
                  {health.db.latency_ms.toFixed(2)} ms
                </div>
                <p className="text-[12px] text-ink-secondary">Pool ping round-trip</p>
              </div>

              <div className="rounded-card border border-line bg-white p-4">
                <div className="flex items-center justify-between">
                  <span className="text-[13px] font-semibold text-ink-strong">ML Service</span>
                  <StatusBadge status={health.ml.status} />
                </div>
                <div className="tabular-nums mt-3 text-[20px] font-bold text-ink-strong">
                  {health.ml.status === "ok"
                    ? `${health.ml.latency_ms.toFixed(2)} ms`
                    : "Unavailable"}
                </div>
                <p className="text-[12px] text-ink-secondary">
                  Listing creation stays online when degraded
                </p>
              </div>
            </div>

            <section className="rounded-card border border-line bg-white p-4 sm:p-5" aria-labelledby="ml-panel-title">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
                <h2 id="ml-panel-title" className="text-[15px] font-bold text-ink-strong">
                  Model artifact & circuit breaker
                </h2>
                <div className="flex items-center gap-2">
                  <span className="text-[12px] text-ink-secondary">Circuit breaker:</span>
                  <StatusBadge status={health.ml.breaker_state} />
                </div>
              </div>

              <dl className="mt-4 grid grid-cols-1 gap-4 text-[13px] sm:grid-cols-3">
                <div className="rounded-control border border-line bg-surface-muted p-3">
                  <dt className="text-[12px] text-ink-secondary">Model version</dt>
                  <dd className="mt-1 font-semibold text-ink-strong">
                    {health.ml.model_version ?? "Unavailable"}
                  </dd>
                </div>

                <div className="rounded-control border border-line bg-surface-muted p-3">
                  <dt className="text-[12px] text-ink-secondary">
                    {isSynthetic ? "Holdout RMSLE (synthetic data)" : "Holdout RMSLE"}
                  </dt>
                  <dd className="tabular-nums mt-1 font-semibold text-ink-strong">
                    {health.ml.rmsle !== undefined ? health.ml.rmsle.toFixed(5) : "—"}
                  </dd>
                </div>

                <div className="rounded-control border border-line bg-surface-muted p-3">
                  <dt className="text-[12px] text-ink-secondary">Training data source</dt>
                  <dd className="mt-1 font-semibold text-ink-strong">
                    {health.ml.data_source ?? "Unavailable"}
                  </dd>
                </div>

                <div className="rounded-control border border-line bg-surface-muted p-3">
                  <dt className="text-[12px] text-ink-secondary">Training rows (90% split)</dt>
                  <dd className="tabular-nums mt-1 font-semibold text-ink-strong">
                    {health.ml.training_rows !== undefined
                      ? health.ml.training_rows.toLocaleString("en-US")
                      : "—"}
                  </dd>
                </div>

                <div className="rounded-control border border-line bg-surface-muted p-3">
                  <dt className="text-[12px] text-ink-secondary">Feature dimensions</dt>
                  <dd className="tabular-nums mt-1 font-semibold text-ink-strong">
                    {health.ml.feature_count !== undefined
                      ? health.ml.feature_count.toLocaleString("en-US")
                      : "—"}
                  </dd>
                </div>

                <div className="rounded-control border border-line bg-surface-muted p-3">
                  <dt className="text-[12px] text-ink-secondary">Consecutive ML failures</dt>
                  <dd className="tabular-nums mt-1 font-semibold text-ink-strong">
                    {health.ml.consecutive_failures} / 5 threshold
                  </dd>
                </div>
              </dl>

              {isSynthetic && (
                <p className="mt-3 text-[12px] text-ink-secondary">
                  Note: Current model was trained on synthetic data rather than the Mercari Kaggle dataset.
                </p>
              )}
            </section>
          </div>
        )
      )}
    </div>
  );
}
