package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"strings"
	"syscall"
	"time"

	"github.com/golang-migrate/migrate/v4"
	_ "github.com/golang-migrate/migrate/v4/database/pgx/v5"
	_ "github.com/golang-migrate/migrate/v4/source/file"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/prometheus/client_golang/prometheus"
	"github.com/s-md-azhar/circulate/api/internal/config"
	"github.com/s-md-azhar/circulate/api/internal/handler"
	"github.com/s-md-azhar/circulate/api/internal/metrics"
	"github.com/s-md-azhar/circulate/api/internal/mlclient"
	"github.com/s-md-azhar/circulate/api/internal/repository"
	"github.com/s-md-azhar/circulate/api/internal/service"
)

func main() {
	cfg := config.Load()
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: parseLogLevel(cfg.LogLevel)}))

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	if err := runMigrations(cfg.DatabaseURL, cfg.MigrationsPath, logger); err != nil {
		logger.Error("database migration failed", slog.String("error", err.Error()))
		os.Exit(1)
	}

	pool, err := pgxpool.New(ctx, cfg.DatabaseURL)
	if err != nil {
		logger.Error("failed to create pgx pool", slog.String("error", err.Error()))
		os.Exit(1)
	}
	defer pool.Close()

	if err := pool.Ping(ctx); err != nil {
		logger.Error("failed to connect to postgres", slog.String("error", err.Error()))
		os.Exit(1)
	}

	if cfg.SeedOnEmpty {
		if err := seedIfEmpty(ctx, pool, cfg.SeedPath, logger); err != nil {
			logger.Warn("database seed skipped or failed", slog.String("error", err.Error()))
		}
	}

	reg := prometheus.DefaultRegisterer
	gatherer := prometheus.DefaultGatherer
	m := metrics.New(reg)

	repo := repository.NewPostgresRepository(pool)
	ml := mlclient.NewClient(cfg.MLServiceURL, cfg.MLTimeout, m)
	svc := service.NewListingService(repo, ml)
	router := handler.NewRouter(svc, logger, m, gatherer, cfg.CORSAllowedOrigins)

	srv := &http.Server{
		Addr:              ":" + cfg.Port,
		Handler:           router,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      15 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	go func() {
		logger.Info("api_listening",
			slog.String("port", cfg.Port),
			slog.String("ml_url", cfg.MLServiceURL),
			slog.Duration("ml_timeout", cfg.MLTimeout),
		)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			logger.Error("http server failed", slog.String("error", err.Error()))
			os.Exit(1)
		}
	}()

	<-ctx.Done()
	logger.Info("api_shutting_down")
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil {
		logger.Error("graceful shutdown error", slog.String("error", err.Error()))
	}
	logger.Info("api_stopped")
}

func runMigrations(databaseURL, migrationsPath string, logger *slog.Logger) error {
	absPath, err := filepath.Abs(migrationsPath)
	if err != nil {
		return fmt.Errorf("resolve migrations path: %w", err)
	}
	if _, statErr := os.Stat(absPath); statErr != nil {
		return fmt.Errorf("migrations directory missing (%s): %w", absPath, statErr)
	}

	pgx5URL := strings.Replace(databaseURL, "postgres://", "pgx5://", 1)
	pgx5URL = strings.Replace(pgx5URL, "postgresql://", "pgx5://", 1)
	sourceURL := "file://" + filepath.ToSlash(absPath)

	m, err := migrate.New(sourceURL, pgx5URL)
	if err != nil {
		return fmt.Errorf("init migrate: %w", err)
	}
	defer func() {
		_, _ = m.Close()
	}()

	if err := m.Up(); err != nil && !errors.Is(err, migrate.ErrNoChange) {
		return fmt.Errorf("apply migrations: %w", err)
	}
	logger.Info("migrations_applied", slog.String("path", absPath))
	return nil
}

func seedIfEmpty(ctx context.Context, pool *pgxpool.Pool, seedPath string, logger *slog.Logger) error {
	var count int
	if err := pool.QueryRow(ctx, `SELECT COUNT(*) FROM listings`).Scan(&count); err != nil {
		return err
	}
	if count > 0 {
		return nil
	}
	rawSQL, err := os.ReadFile(seedPath)
	if err != nil {
		return fmt.Errorf("read seed file %s: %w", seedPath, err)
	}
	if _, err := pool.Exec(ctx, string(rawSQL)); err != nil {
		return fmt.Errorf("exec seed sql: %w", err)
	}
	logger.Info("database_seeded", slog.String("path", seedPath))
	return nil
}

func parseLogLevel(raw string) slog.Level {
	switch strings.ToLower(strings.TrimSpace(raw)) {
	case "debug":
		return slog.LevelDebug
	case "warn":
		return slog.LevelWarn
	case "error":
		return slog.LevelError
	default:
		return slog.LevelInfo
	}
}
