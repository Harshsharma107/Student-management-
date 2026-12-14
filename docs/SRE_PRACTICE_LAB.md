# SRE Practice Lab Guide (Beginner-Friendly)

Welcome! This project is designed to let you practice real-world **Site Reliability Engineering (SRE)** concepts on a real application—not a toy script.

---

## 1. The 4 Golden Signals (Observed in This App)

Google's SRE handbook defines **4 Golden Signals** for monitoring any service:

| Signal | What It Measures | Metric in EduPulse (`/metrics`) |
| --- | --- | --- |
| **Latency** | How long requests take | `sms_http_request_duration_seconds_bucket` |
| **Traffic** | Requests per second | `sms_http_requests_total` |
| **Errors** | Failed requests (`5xx` / `4xx`) | `sms_http_requests_total{status_code=~"5.."}` |
| **Saturation** | How busy/full the system is | `sms_http_inflight_requests` |

Open **Grafana** at `http://localhost:3000` (user: `admin`, pass: `admin`) -> **Dashboards** -> **EduPulse SRE Golden Signals** to see these live.

---

## 2. Liveness (`/health`) vs Readiness (`/ready`)

- **`GET /health` (Liveness):** Answers *"Is the Python process alive?"* If this fails, Docker or Kubernetes **restarts** the container.
- **`GET /ready` (Readiness):** Answers *"Can this container serve traffic right now?"* It executes `SELECT 1` against PostgreSQL. If the DB is down, `/ready` returns `HTTP 503`, telling Kubernetes/load balancers to **stop sending user traffic** here without needlessly restarting the app.

### Lab Exercise 1: Simulate a Database Outage
1. Check normal readiness:
   ```bash
   curl -i http://localhost/ready
   # Expected: HTTP/1.1 200 OK
   ```
2. Stop PostgreSQL while leaving FastAPI running:
   ```bash
   docker compose stop postgres
   curl -i http://localhost/ready
   # Expected: HTTP/1.1 503 Service Unavailable
   ```
3. Watch `sms_database_up` drop to `0` in Prometheus (`http://localhost:9090`) and trigger the `EduPulseDatabaseDown` alert in `monitoring/prometheus/alert_rules.yml`.
4. Recover:
   ```bash
   docker compose start postgres
   ```

---

## 3. Structured Logging with Loki & Request Tracing

Every request gets a unique `X-Request-ID` response header and emits structured JSON logs:
```json
{"timestamp":"...","level":"INFO","logger":"app.main","message":"GET /api/v1/students -> 200 (4.12 ms)","request_id":"a1b2c3d4e5f6","status_code":200}
```
In Grafana **Explore -> Loki**, try LogQL queries:
- `{container="sms-app"} |= "ERROR"`
- `{container="sms-app"} | json | status_code >= 400`

---

## 4. Essential Linux & Docker Commands for SRE

```bash
# Inspect running containers and resource usage (CPU/Mem)
docker compose ps
docker stats

# Tail live structured logs
docker compose logs -f app

# Open a shell inside the running Postgres container
docker exec -it sms-postgres psql -U sms_user -d student_management

# Run Alembic migration inside the app container
docker exec -it sms-app alembic current
```

---

## 5. Kubernetes Deployment Lab (`kubernetes/`)

Apply manifests to a local cluster (Minikube / kind / k3s) — see [kubernetes/SCALING.md](../kubernetes/SCALING.md) for creating Secrets safely and scaling:
```bash
kubectl apply -f kubernetes/namespace.yaml
kubectl apply -f kubernetes/postgres.yaml
kubectl apply -f kubernetes/app-deployment.yaml
kubectl apply -f kubernetes/ingress-hpa.yaml

# Watch pods & probes
kubectl get pods -n edupulse-sms -w
kubectl describe pod -n edupulse-sms -l app=edupulse-api
```

---

## 6. Terraform AWS EC2 Lab (`terraform/`)

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
# terraform apply
```
Remember to run `terraform destroy` when finished practicing to avoid AWS charges!
