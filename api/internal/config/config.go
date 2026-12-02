package config

import (
	"os"
	"strconv"
	"strings"
	"time"
)

// Config holds runtime configuration parsed from environment variables.
type Config struct {
	Port               string
	DatabaseURL        string
	MLServiceURL       string
	MLTimeout          time.Duration
	CORSAllowedOrigins []string
	MigrationsPath     string
	SeedPath           string
	SeedOnEmpty        bool
	LogLevel           string
}

// Load reads configuration from environment variables with safe local defaults.
func Load() Config {
	port := strings.TrimSpace(os.Getenv("API_PORT"))
	if port == "" {
		port = strings.TrimSpace(os.Getenv("PORT"))
	}
	if port == "" {
		port = "8080"
	}

	dbURL := strings.TrimSpace(os.Getenv("DATABASE_URL"))
	if dbURL == "" {
		dbURL = "postgres://circulate:circulate_dev_pw@localhost:5432/circulate?sslmode=disable"
	}

	mlURL := strings.TrimSpace(os.Getenv("ML_SERVICE_URL"))
	if mlURL == "" {
		mlURL = "http://localhost:8000"
	}

	timeoutMS := 500
	if raw := strings.TrimSpace(os.Getenv("ML_TIMEOUT_MS")); raw != "" {
		if parsed, err := strconv.Atoi(raw); err == nil && parsed > 0 {
			timeoutMS = parsed
		}
	}

	originsRaw := strings.TrimSpace(os.Getenv("CORS_ALLOWED_ORIGINS"))
	if originsRaw == "" {
		originsRaw = "http://localhost:3000"
	}
	var origins []string
	for _, item := range strings.Split(originsRaw, ",") {
		if trimmed := strings.TrimSpace(item); trimmed != "" {
			origins = append(origins, trimmed)
		}
	}

	migrationsPath := strings.TrimSpace(os.Getenv("MIGRATIONS_PATH"))
	if migrationsPath == "" {
		migrationsPath = "../db/migrations"
	}

	seedPath := strings.TrimSpace(os.Getenv("SEED_PATH"))
	if seedPath == "" {
		seedPath = "../db/seed/seed.sql"
	}

	seedOnEmpty := true
	if raw := strings.TrimSpace(os.Getenv("SEED_ON_EMPTY")); raw != "" {
		seedOnEmpty = strings.EqualFold(raw, "true") || raw == "1"
	}

	logLevel := strings.TrimSpace(os.Getenv("LOG_LEVEL"))
	if logLevel == "" {
		logLevel = "info"
	}

	return Config{
		Port:               port,
		DatabaseURL:        dbURL,
		MLServiceURL:       strings.TrimRight(mlURL, "/"),
		MLTimeout:          time.Duration(timeoutMS) * time.Millisecond,
		CORSAllowedOrigins: origins,
		MigrationsPath:     migrationsPath,
		SeedPath:           seedPath,
		SeedOnEmpty:        seedOnEmpty,
		LogLevel:           logLevel,
	}
}
