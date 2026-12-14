# EduPulse — Student Management System + SRE Practice Lab

A production-ready **Student Management Web Application** combined with a hands-on **Site Reliability Engineering (SRE) & DevOps Practice Lab**.

---

## Project Structure

```text
Student_management_system/
├── frontend/                  # HTML5, CSS3, Bootstrap 5, Chart.js, ES6 JavaScript
├── backend/
│   ├── app/                   # FastAPI core, ORM models, Pydantic schemas, routers, seed
│   ├── alembic/               # Database migration scripts
│   └── alembic.ini
├── monitoring/
│   ├── prometheus/            # Scrape config & SRE alert rules
│   ├── grafana/               # Provisioned datasources & Golden Signals dashboard
│   ├── loki/                  # Loki log storage config
│   └── promtail/              # Docker container log shipper
├── nginx/                     # Reverse proxy, timeouts & JSON access logging
├── docker/                    # Container entrypoint script
├── kubernetes/                # Deployment, Service, Probes, Ingress, HPA & Scaling guide
├── terraform/                 # AWS VPC, Security Group & EC2 Docker host IaC
├── scripts/                   # Local load generator, health check, Linux diagnostics, DB backup
├── sre-practice/              # 10 hands-on SRE incident & troubleshooting scenarios
├── deployment/                # Linux server management & AWS EC2 deployment guides
├── architecture/              # System & database ERD architecture docs
├── docs/                      # Quick-start SRE Practice Lab reference
├── tests/                     # Pytest integration suite (auth, CRUD, DB, probes, errors)
├── .github/workflows/         # GitHub Actions CI/CD (Ruff, Alembic, Pytest, Docker GHCR)
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── requirements.txt
```

---

## Quick Start

### Option 1: Full Docker Compose SRE Stack (Recommended)

1. Copy the environment template and set your own strong passwords and `SECRET_KEY`:
   ```bash
   cp .env.example .env
   ```
2. Build and start PostgreSQL, FastAPI, Nginx, Prometheus, Loki, Promtail, and Grafana:
   ```bash
   docker compose up -d --build
   ```
3. Open the services:
   - **App (via Nginx):** `http://localhost`
   - **Swagger API Docs:** `http://localhost/docs`
   - **Prometheus:** `http://localhost:9090`
   - **Grafana:** `http://localhost:3000` (sign in with `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` from `.env`)

### Option 2: Local Python Development (Windows / Linux)

1. Create and activate a virtual environment, then install dependencies:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Configure `.env` from `.env.example` (set `DEFAULT_ADMIN_PASSWORD` and `SECRET_KEY`), run migrations, and start the server:
   ```bash
   alembic -c backend/alembic.ini upgrade head
   uvicorn app.main:app --app-dir backend --reload
   ```
3. Open `http://127.0.0.1:8000` and sign in with the credentials you set in `.env`.

---

## Running Tests & Linter Locally

```bash
ruff check backend/app tests
pytest -v
```

Tests use an isolated temporary SQLite database (`test_sms.db`) and dynamically generated test credentials—they never touch production data.

---

## SRE Learning & Deployment Guides

- **10 Practical SRE Scenarios:** [sre-practice/README.md](sre-practice/README.md)
- **System & DB Architecture:** [architecture/SYSTEM_ARCHITECTURE.md](architecture/SYSTEM_ARCHITECTURE.md)
- **Linux Server Operations:** [deployment/LINUX_SERVER_GUIDE.md](deployment/LINUX_SERVER_GUIDE.md)
- **AWS EC2 Deployment:** [deployment/AWS_EC2_DEPLOYMENT.md](deployment/AWS_EC2_DEPLOYMENT.md)
- **Kubernetes Scaling:** [kubernetes/SCALING.md](kubernetes/SCALING.md)
- **Terraform AWS Lab:** [terraform/](terraform/)
