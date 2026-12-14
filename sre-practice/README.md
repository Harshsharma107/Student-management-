# SRE Practical Scenarios & Safe Local Exercises

> **Safety Rule:** Always run these exercises against your **local test environment** (`docker compose` or local `uvicorn`). Never run fault simulations against a public or production system.

---

## Scenario Index

| # | Scenario | Guide |
| --- | --- | --- |
| 1 | Website Downtime | [01-availability-and-containers.md](01-availability-and-containers.md#scenario-1-website-downtime) |
| 2 | High CPU Usage | [02-resources-and-performance.md](02-resources-and-performance.md#scenario-2-high-cpu-usage) |
| 3 | High Memory Usage | [02-resources-and-performance.md](02-resources-and-performance.md#scenario-3-high-memory-usage) |
| 4 | Slow API Response | [02-resources-and-performance.md](02-resources-and-performance.md#scenario-4-slow-api-response) |
| 5 | Database Connection Failure | [03-database-errors-and-alerting.md](03-database-errors-and-alerting.md#scenario-5-database-connection-failure) |
| 6 | Failed Deployment | [01-availability-and-containers.md](01-availability-and-containers.md#scenario-6-failed-deployment) |
| 7 | Application Container Failure | [01-availability-and-containers.md](01-availability-and-containers.md#scenario-7-application-container-failure) |
| 8 | Increasing HTTP Error Rates | [03-database-errors-and-alerting.md](03-database-errors-and-alerting.md#scenario-8-increasing-http-error-rates) |
| 9 | Monitoring & Alert Configuration | [03-database-errors-and-alerting.md](03-database-errors-and-alerting.md#scenario-9-monitoring-and-alert-configuration) |
| 10 | Application Recovery & Rollback | [01-availability-and-containers.md](01-availability-and-containers.md#scenario-10-application-recovery-and-rollback) |

---

## Supporting Local Tools (`scripts/`)

- `scripts/check_health.sh` — Checks `/health`, `/ready`, and `/metrics`.
- `scripts/simulate_load.py` — Generates controlled concurrent traffic against your local server.
- `scripts/linux_diagnostics.sh` — Runs read-only Linux CPU, memory, disk, and process checks.
- `scripts/backup_db.sh` — Creates a timestamped PostgreSQL backup using `pg_dump`.
