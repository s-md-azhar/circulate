# syntax=docker/dockerfile:1
FROM golang:1.22-alpine AS builder

WORKDIR /src
COPY api/go.mod api/go.sum ./api/
RUN cd api && go mod download

COPY api/ ./api/
RUN cd api && CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /out/circulate-api ./cmd/server

FROM alpine:3.20

RUN apk add --no-cache ca-certificates wget
WORKDIR /app

COPY --from=builder /out/circulate-api /app/circulate-api
COPY db/migrations /app/db/migrations
COPY db/seed/seed.sql /app/db/seed/seed.sql

ENV API_PORT=8080 \
    MIGRATIONS_PATH=/app/db/migrations \
    SEED_PATH=/app/db/seed/seed.sql \
    SEED_ON_EMPTY=true

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://localhost:8080/healthz >/dev/null 2>&1 || exit 1

CMD ["/app/circulate-api"]
