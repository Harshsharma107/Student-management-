# SRE Lab Part 1: Availability, Containers, Deployments & Rollback

---

## Scenario 1: Website Downtime

### What happened?
Users report `502 Bad Gateway` or `Connection refused` when visiting `http://localhost`. Either the Nginx reverse proxy or the `sms-app` FastAPI container stopped or became unreachable.

### Safe Local Simulation
```bash
docker compose stop app
curl -i http://localhost/health
```

### How to detect the problem
- Browser or `curl` returns `502 Bad Gateway` (Nginx up, FastAPI down) or connection refused (Nginx down).
- Prometheus alert `EduPulseAppDown` fires (`up{job="edupulse-sms-api"} == 0`).
- Grafana **PostgreSQL Readiness** / **Request Rate** panels drop to zero.

### Which tool to use
- `docker compose ps` / `docker ps -a`
- `curl -i`
- Prometheus (`http://localhost:9090/alerts`)
- Nginx error logs (`docker compose logs nginx`)

### How to troubleshoot
```bash
# 1. Check container status
docker compose ps

# 2. Inspect Nginx upstream errors
docker compose logs --tail=50 nginx

# 3. Inspect FastAPI startup/crash logs
docker compose logs --tail=50 app
```

### How to fix the problem
```bash
docker compose up -d app
./scripts/check_health.sh http://localhost
```

### How to prevent recurrence
- Keep Docker `restart: unless-stopped` and `HEALTHCHECK` configured in `Dockerfile`.
- Configure Kubernetes `livenessProbe` (`/health`) and `readinessProbe` (`/ready`) with `replicas >= 2`.
- Monitor uptime continuously with Prometheus blackbox/scrape alerts.

---

## Scenario 6: Failed Deployment

### What happened?
A new release is pushed with a broken Alembic migration, missing environment variable (e.g., `SECRET_KEY` missing in production), or syntax error, causing the new container to exit on startup.

### Safe Local Simulation
1. Temporarily set `APP_ENV=production` and clear `SECRET_KEY=` in a test shell or `.env.test`.
2. Try starting the app container or running `uvicorn`:
   ```bash
   APP_ENV=production SECRET_KEY="" PYTHONPATH=backend .venv/bin/uvicorn app.main:app
   ```
   Observe the explicit startup validation failure (`SECRET_KEY environment variable must be set in production`).

### How to detect the problem
- CI/CD pipeline (`lint-and-test` in `.github/workflows/ci-cd.yml`) fails before image push.
- During container rollout, `docker compose ps` shows `Restarting` or `Exit 1`, or Kubernetes shows `CrashLoopBackOff`.

### Which tool to use
- GitHub Actions workflow logs
- `docker compose logs app`
- `kubectl describe pod <pod> -n edupulse-sms`

### How to troubleshoot
```bash
docker compose logs --tail=100 app
# Check if Alembic migration failed or an env variable is missing
docker compose config
```

### How to fix the problem
1. Restore the missing environment variable in `.env` (or Kubernetes Secret) or fix the broken migration.
2. Re-run `alembic -c backend/alembic.ini upgrade head` and restart the service.
3. If unfixable immediately, roll back to the previous known-good container tag (see Scenario 10).

### How to prevent recurrence
- Gate deployments on GitHub Actions running `ruff`, `alembic upgrade head`, and `pytest -v`.
- Validate required environment variables at startup via Pydantic (`Settings` in `backend/app/core/config.py`).

---

## Scenario 7: Application Container Failure

### What happened?
The `sms-app` container unexpectedly crashes or exits (OOMKilled exit code `137`, unhandled startup error, or corrupted filesystem state).

### Safe Local Simulation
```bash
docker compose kill -s SIGKILL app
docker compose ps -a
```

### How to detect the problem
- `docker compose ps -a` shows `Exited (137)` or `Unhealthy`.
- Prometheus `up{job="edupulse-sms-api"} == 0` triggers `EduPulseAppDown`.

### Which tool to use
- `docker inspect sms-app --format='{{json .State}}'`
- `docker events --since 10m`
- Grafana + Loki (`{container="sms-app"}`)

### How to troubleshoot
```bash
# Inspect exit code and OOMKilled flag
docker inspect sms-app --format='ExitCode={{.State.ExitCode}} OOMKilled={{.State.OOMKilled}} Error={{.State.Error}}'

# View logs right before crash
docker compose logs --tail=100 app
```

### How to fix the problem
```bash
docker compose up -d --force-recreate app
curl -s http://localhost/ready
```

### How to prevent recurrence
- Set container memory limits and Kubernetes `resources.limits` carefully so leaks are caught early.
- Run at least 2 replicas behind a load balancer / Ingress so one container restart causes zero user downtime.

---

## Scenario 10: Application Recovery and Rollback

### What happened?
A newly deployed version (`v1.1.0`) introduces a severe bug or performance regression in production, and you must restore service to `v1.0.0` immediately.

### Safe Local Simulation
1. Tag your current working image as `v1.0.0`:
   ```bash
   docker tag student_management_system-app:latest edupulse-sms:v1.0.0
   ```
2. Practice switching back to `v1.0.0` (or rolling back an Alembic migration by one revision if schema changed).

### How to detect the problem
- Elevated `5xx` error rate or latency spike in Grafana right after a deployment timestamp.

### Which tool to use
- Docker image tags / Git tags
- `alembic downgrade -1` (only if a backward-compatible DB rollback is needed)
- `kubectl rollout undo` (in Kubernetes)

### How to troubleshoot
1. Confirm the issue started immediately after the latest deploy commit/tag.
2. Check Loki logs filtered by `level="ERROR"` to confirm the regression is in the new release.

### How to fix the problem
- **Docker Compose:** Update the image tag in `docker-compose.yml` (or `.env`) to `v1.0.0` and run `docker compose up -d app`.
- **Kubernetes:**
  ```bash
  kubectl rollout undo deployment/edupulse-api -n edupulse-sms
  kubectl rollout status deployment/edupulse-api -n edupulse-sms
  ```
- **Database (only if schema changed):**
  ```bash
  alembic -c backend/alembic.ini downgrade -1
  ```

### How to prevent recurrence
- Always tag immutable release images (`ghcr.io/<repo>:<git-sha>`) rather than relying only on `latest`.
- Keep database migrations **backward-compatible** (add nullable columns first, drop old columns in a later release) so code rollbacks never break the DB.
