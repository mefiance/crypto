# Purpose

This repository is a hands-on engineering playground built incrementally to learn real-world **backend architecture**, **DevOps / platform engineering**, and **machine learning**.

## Evolution & Milestones

1. **v0.1–v0.2 — Refactor & Web Stack**
   - Started as a single synchronous Python loop writing to DuckDB.
   - Refactored into a clean modular package (`app/`) using the **Repository Pattern** and **12-Factor environment configuration** so storage and analytics stay decoupled.
   - Replaced blocking polling/charts with a **FastAPI** backend, live **WebSockets**, a **React + TypeScript** dashboard behind **Nginx**, **PostgreSQL**, Docker Compose, and **GitHub Actions CI**.

2. **v0.3–v0.6 — Kubernetes, Helm, Terraform & GitOps**
   - Deployed the full stack to local **Kubernetes (`k3s` via `k3d`)** with health probes (`/healthz`), persistent volumes, ConfigMaps, Secrets, and Ingress.
   - Packaged manifests into a reusable **Helm chart** (`charts/crypto/`) for zero-downtime upgrades and rollbacks.
   - Managed infrastructure declaratively with **Terraform** (`infra/`) using sensitive environment variables (`TF_VAR_*`).
   - Closed the CI/CD loop with **GHCR** image publishing and **ArgoCD** GitOps (`prune` + `selfHeal`).

3. **v0.7 — Platform Observability**
   - Kept observability cleanly separated from the app chart inside `monitoring/`.
   - Added **Prometheus** + **Grafana** (Dashboard-as-Code), a dedicated **PostgreSQL exporter** pod for database health, and centralized pod logging via **Grafana Loki** + **Grafana Alloy**.
