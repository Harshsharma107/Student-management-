# SRE Lab Part 3: Database Failures, HTTP Error Spikes & Alerting

---

## Scenario 5: Database Connection Failure

### What happened?
PostgreSQL stops, restarts, runs out of connections, or has wrong credentials—causing API endpoints to fail and `/ready` to return `HTTP 503`.

### Safe Local Simulation
In Docker Compose:
```bash
docker compose stop postgres
curl -i http://localhost/ready
# Expected: HTTP/1.1 503 Service Unavailable {"status":"not_ready","checks":{"database":"unreachable"}}
```
Or locally without Docker, temporarily start Uvicorn with `SIMULATE_DB_FAILURE=true` and check `GET /ready`.

### How to detect the problem
- `GET /ready` returns `HTTP 503` while `GET /health` still returns `HTTP 200`.
- Prometheus gauge `sms_database_up` flips from `1` to `0`, firing `EduPulseDatabaseDown`.
- Grafana **PostgreSQL Readiness** stat turns red (`DOWN`).

### Which tool to use
- `curl -i http://localhost/ready`
- `docker compose logs postgres`
- `pg_isready` inside `sms-postgres`

### How to troubleshoot
```bash
# 1. Check PostgreSQL container health
docker compose ps postgres
docker compose logs --tail=50 postgres

# 2. Test connectivity directly from app container
docker exec -it sms-postgres pg_isready -U sms_user -d student_management
```

### How to fix the problem
```bash
docker compose start postgres
# Wait for healthy status, then verify readiness
curl -i http://localhost/ready
```

### How to prevent recurrence
- Keep `depends_on: postgres: condition: service_healthy` in `docker-compose.yml`.
- Use `pool_pre_ping=True` in SQLAlchemy (`backend/app/core/database.py`) to recycle stale connections automatically.
- Persist DB data on a named volume (`postgres_data`) and schedule regular `scripts/backup_db.sh` backups.

---

## Scenario 8: Increasing HTTP Error Rates

### What happened?
The proportion of HTTP `5xx` or `4xx` responses climbs rapidly due to a bad client payload, expired auth secrets, or an unhandled backend/DB error.

### Safe Local Simulation
Send 25 unauthorized or invalid requests to observe Prometheus counters and structured logs:
```bash
python scripts/simulate_load.py --url http://127.0.0.1:8000/api/v1/students --requests 25 --concurrency 5
curl -s http://127.0.0.1:8000/metrics | grep sms_http_requests_total
```

### How to detect the problem
- Grafana **5xx Error Rate (%)** and **Request Rate & HTTP Errors by Status Code** panels spike.
- Prometheus alert `EduPulseHigh5xxErrorRate` fires when 5xx exceeds 5% for 2 minutes.

### Which tool to use
- Prometheus (`sum by (endpoint, status_code) (rate(sms_http_requests_total[5m]))`)
- Loki LogQL: `{container="sms-app"} | json | status_code >= 500`
- `X-Request-ID` header from failed HTTP responses to trace exact log lines

### How to troubleshoot
1. Copy the `X-Request-ID` returned in the JSON error response (`error.request_id`).
2. Search Loki or `docker compose logs app | grep <request_id>` to see the full stack trace.
3. Group errors in Prometheus by `endpoint` to pinpoint the failing route.

### How to fix the problem
- Fix validation/edge-case bugs in the failing router or restore the broken dependency.
- Ensure centralized exception handlers (`backend/app/core/exceptions.py`) convert expected failures to clean `4xx` statuses instead of `500`.

### How to prevent recurrence
- Add regression Pytest cases in `tests/` for every bug found.
- Alert on error-budget burn rate before users notice widespread failures.

---

## Scenario 9: Monitoring and Alert Configuration

### What happened?
Without proactive alerts, teams only discover outages when users complain. Here you verify and tune Prometheus alert rules and Grafana dashboards.

### Safe Local Exercise
1. Open Prometheus Alerts UI: `http://localhost:9090/alerts`.
2. Inspect [monitoring/prometheus/alert_rules.yml](../monitoring/prometheus/alert_rules.yml):
   - `EduPulseAppDown` (`up == 0` for `30s`)
   - `EduPulseDatabaseDown` (`sms_database_up == 0` for `30s`)
   - `EduPulseHigh5xxErrorRate` (`> 5%` for `2m`)
   - `EduPulseHighLatencyP95` (`> 0.5s` for `3m`)
3. Stop `postgres` (`docker compose stop postgres`) and watch `EduPulseDatabaseDown` transition from `Inactive` -> `Pending` -> `Firing` in Prometheus!
4. Restart `postgres` (`docker compose start postgres`) and verify the alert auto-resolves.

### How to prevent alert fatigue
- Alert on **symptoms** (user-facing error rate, latency, readiness down) rather than noisy transient spikes.
- Use `for:` durations (e.g., `30s`, `2m`) so momentary restarts don't wake engineers unnecessarily.
- Route alerts to Alertmanager (Slack / Email / PagerDuty) once you add an Alertmanager container.
