# SRE Lab Part 2: CPU, Memory & API Latency

---

## Scenario 2: High CPU Usage

### What happened?
The FastAPI worker process or host CPU spikes near 100%, starving concurrent requests and causing timeouts.

### Safe Local Simulation
Run the local load generator with moderate concurrency against `http://127.0.0.1:8000`:
```bash
python scripts/simulate_load.py --url http://127.0.0.1:8000/api/v1/dashboard/summary --requests 300 --concurrency 20
```

### How to detect the problem
- Grafana **System Resource Usage — Process CPU** panel spikes.
- Linux `top` / `htop` or `docker stats` shows `sms-app` near 100% CPU.
- Kubernetes HPA (`kubernetes/ingress-hpa.yaml`) scales pods when CPU > 70%.

### Which tool to use
- `docker stats`
- Linux `top`, `htop`, `mpstat 1`
- Grafana panel: `rate(process_cpu_seconds_total[1m])`

### How to troubleshoot
```bash
# Container CPU & memory live snapshot
docker stats --no-stream

# Inside Linux host: identify top CPU threads
top -H -p $(pgrep -f uvicorn | head -n1)
```
Also inspect Prometheus `sms_http_requests_total` by `endpoint` to see which route is receiving abnormal traffic or heavy computation.

### How to fix the problem
- Tune `UVICORN_WORKERS` appropriately for available CPU cores.
- Add pagination limits (`page_size <= 100`, already enforced in routers) and database indexes on hot filter columns.
- Scale horizontally (`kubectl scale deployment/edupulse-api --replicas=4 -n edupulse-sms`).

### How to prevent recurrence
- Enforce query pagination and rate limiting in Nginx (`limit_req_zone`).
- Configure Kubernetes `HorizontalPodAutoscaler` and CPU `requests`/`limits`.

---

## Scenario 3: High Memory Usage

### What happened?
The application's Resident Set Size (RSS) grows steadily until the Linux OOM killer terminates the container (`Exit 137`).

### Safe Local Simulation
Monitor baseline RSS while sending bursts of `/api/v1/students` queries:
```bash
python scripts/simulate_load.py --url http://127.0.0.1:8000/health --requests 200 --concurrency 10
curl -s http://127.0.0.1:8000/metrics | grep process_resident_memory_bytes
```

### How to detect the problem
- Grafana **System Resource Usage — Process Memory (RSS)** shows a continuous upward staircase without plateauing.
- `free -h` shows available RAM dropping and swap increasing.

### Which tool to use
- Grafana (`process_resident_memory_bytes`)
- `free -h`, `vmstat 1 5`, `ps aux --sort=-%mem | head`
- `docker stats`

### How to troubleshoot
```bash
# Check host memory & swap
free -h

# Check top memory-consuming processes
ps aux --sort=-%mem | head -n 10

# Check if container hit memory limit previously
dmesg -T | grep -i "killed process" || true
```

### How to fix the problem
- Restart the affected worker/container gracefully (`docker compose restart app`).
- Ensure database sessions are always closed (`get_db()` uses `try ... finally: db.close()`).
- Enforce bounded result sets (never load unbounded `.all()` tables into memory in request handlers).

### How to prevent recurrence
- Set realistic memory `limits` in `kubernetes/app-deployment.yaml` (`512Mi`).
- Alert when RSS exceeds 80% of container memory limit.

---

## Scenario 4: Slow API Response

### What happened?
API responses still return `200 OK`, but p95 latency jumps from `< 50 ms` to `> 500 ms` (or times out at Nginx `60s`), degrading user experience.

### Safe Local Simulation
Run concurrent requests against dashboard/report endpoints and inspect latency histogram metrics:
```bash
python scripts/simulate_load.py --url http://127.0.0.1:8000/ready --requests 200 --concurrency 15
```

### How to detect the problem
- Prometheus alert `EduPulseHighLatencyP95` fires (`histogram_quantile(0.95, ...) > 0.5`).
- Grafana **API Response Time (p50 & p95)** climbs above threshold.
- Structured logs show high `"duration_ms"` values and Nginx logs show high `"upstream_response_time"`.

### Which tool to use
- Grafana (p50/p95 Latency panel)
- Loki LogQL: `{container="sms-app"} | json | duration_ms > 200`
- Nginx `access.log` (`request_time` vs `upstream_response_time`)
- PostgreSQL `EXPLAIN ANALYZE`

### How to troubleshoot
1. Compare Nginx `$request_time` vs `$upstream_response_time`: if both are high, the bottleneck is in FastAPI or PostgreSQL.
2. Query `sms_http_request_duration_seconds_bucket` by `endpoint` in Prometheus to isolate the slow route.
3. Run `EXPLAIN ANALYZE` on slow PostgreSQL queries to check for missing indexes or sequential scans.

### How to fix the problem
- Add composite SQLAlchemy indexes (e.g., `ix_students_course_status`, `ix_attendance_date_course`).
- Use `joinedload(...)` to avoid N+1 query loops.
- Increase `DB_POOL_SIZE` if connections are queuing under concurrency.

### How to prevent recurrence
- Track p95 latency SLOs (`< 300 ms`) in Grafana and run load tests in staging before major releases.
