# Crypto Analytics & DevOps Playground

A real-time cryptocurrency price, spread, correlation, and anomaly monitoring web app built as a hands-on backend, DevOps, and (upcoming) machine learning engineering playground.

See [PURPOSE.md](PURPOSE.md) for the learning goals and architectural decisions behind this project.

## Architecture

```text
Browser (http://localhost:8080)
  └── Nginx (React + TypeScript SPA, reverse proxy for /api & /ws)
        └── FastAPI Backend (REST + live WebSockets + /healthz + /metrics)
              ├── Binance & Bybit public market APIs
              └── PostgreSQL 16 (live ticks, daily candles, correlations, anomalies)

Platform & DevOps Layer (k3s / k3d)
  ├── CI/CD: GitHub Actions (pytest + Postgres service, frontend lint/build, GHCR publish)
  ├── Packaging & IaC: Helm (charts/crypto) + Terraform (infra/)
  ├── GitOps: ArgoCD (automated sync, prune, self-heal)
  └── Observability: Prometheus + Grafana (Dashboard-as-Code) + postgres-exporter + Loki & Alloy
```

## Repository Structure

| Path | Description |
|---|---|
| `app/` | FastAPI backend, WebSocket broadcaster, exchange clients, pure-Python analytics, PostgreSQL repository, and Prometheus `/metrics` |
| `frontend/` | React + TypeScript (Vite) live dashboard & multi-stage Nginx container |
| `tests/` | `pytest` unit tests + PostgreSQL integration test |
| `k8s/` | Raw Kubernetes manifests for `k3s` |
| `charts/crypto/` | Reusable Helm chart parameterized via `values.yaml` |
| `infra/` | Terraform HCL managing the Helm release with sensitive env variables |
| `argocd/` | ArgoCD `Application` manifest for GitOps deployment |
| `monitoring/` | Standalone observability stack (`kube-prometheus-stack`, `postgres-exporter`, Loki, Grafana Alloy, Dashboard-as-Code) |
| `.github/workflows/` | GitHub Actions CI pipeline and GHCR image publishing |

## UML Class Diagram

```mermaid
classDiagram
    class Settings {
        +list~str~ symbols
        +str database_url
        +int poll_interval_seconds
        +str historical_interval
        +int anomaly_window_days
        +float anomaly_z_threshold
        +load_settings() Settings
    }

    class StorageRepository {
        <<interface>>
        +init_db() None
        +save_price(tick) None
        +save_candles(candles) None
        +count_candles(symbol) int
        +get_recent_baseline_prices(symbol, limit) list~float~
        +get_aligned_candle_prices(sym1, sym2) tuple
        +save_correlation(result) None
        +save_anomaly(result) None
    }

    class PostgresStorage {
        +str database_url
        -_connect() Connection
        +init_db() None
        +save_price(tick) None
        +save_candles(candles) None
        +count_candles(symbol) int
        +get_recent_baseline_prices(symbol, limit) list~float~
        +get_aligned_candle_prices(sym1, sym2) tuple
        +save_correlation(result) None
        +save_anomaly(result) None
    }

    class ConnectionManager {
        +list~WebSocket~ clients
        +connect(ws) None
        +disconnect(ws) None
        +broadcast(data) None
    }

    class FastAPIApp {
        +health_check() dict
        +metrics() Response
        +get_snapshot() dict
        +websocket_endpoint(ws) None
        +collector_loop() None
    }

    class PriceTick {
        +str exchange
        +str symbol
        +float price
        +float change_24h_pct
        +float low_24h
        +float high_24h
        +datetime timestamp
        +to_dict() dict
    }

    class PriceComparison {
        +str symbol
        +float binance_price
        +float bybit_price
        +float spread_abs
        +float spread_pct
        +to_dict() dict
    }

    class CorrelationResult {
        +str symbol1
        +str symbol2
        +float correlation
        +str meaning
        +datetime timestamp
        +to_dict() dict
    }

    class AnomalyResult {
        +str symbol
        +float price
        +float baseline_mean
        +float baseline_std
        +float deviation
        +bool is_anomaly
        +to_dict() dict
    }

    PostgresStorage ..|> StorageRepository : implements
    FastAPIApp --> ConnectionManager : broadcasts via
    FastAPIApp --> StorageRepository : persists via
    FastAPIApp --> Settings : configured by
    StorageRepository ..> PriceTick : stores
    StorageRepository ..> CorrelationResult : stores
    StorageRepository ..> AnomalyResult : stores
    FastAPIApp ..> PriceComparison : emits
```

## Quick Start

### 1. Run Locally with Docker Compose
```zsh
docker compose up --build
```
Open **http://localhost:8080** for the live WebSocket dashboard.

### 2. Run on Local Kubernetes (`k3s` via `k3d`)
```zsh
k3d cluster create crypto -p "8080:80@loadbalancer"
docker build -t crypto-backend:local .
docker build -t crypto-frontend:local ./frontend
k3d image import crypto-backend:local crypto-frontend:local -c crypto

helm upgrade --install crypto ./charts/crypto -n crypto --create-namespace
```

### 3. Run Tests
```zsh
# Unit tests (no database required)
pytest -v

# Full suite including PostgreSQL integration test
TEST_DATABASE_URL=postgresql://crypto:cryptopass@localhost:5432/cryptodb pytest -v
```
