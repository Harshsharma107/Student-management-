# Production Deployment Architecture & Vercel + PostgreSQL Guide

## 1. Architecture Evaluation: Full-Stack Vercel vs. Split SRE Stack

Vercel executes Python FastAPI applications as **ephemeral serverless functions** with a read-only deployment filesystem (`/var/task`). Therefore:
- It **cannot** persist local SQLite files (`sms_local.db`) across requests or restarts.
- It **cannot** run `docker-compose.yml` sidecars (PostgreSQL, Nginx, Prometheus, Grafana, Loki, Promtail).

### Recommended Architectures

1. **Cloud Demo / Serverless Architecture (Quickest Public Deployment):**
   - **Frontend + FastAPI API:** Vercel (`[tool.vercel] entrypoint = "backend.app.main:app"`).
   - **Persistent PostgreSQL:** External managed PostgreSQL (**Neon**, **Supabase**, or **Railway Postgres**).
   - **Required Vercel Environment Variables:**
     - `APP_ENV=production`
     - `SECRET_KEY=<32+ random chars>`
     - `DATABASE_URL=postgresql+psycopg://<user>:<password>@<host>/<db>?sslmode=require` (standard `postgres://` or `postgresql://` URLs are automatically normalized to `postgresql+psycopg://`)
     - `ADMIN_USERNAME=admin`
     - `ADMIN_EMAIL=admin@edupulse.edu`
     - `ADMIN_PASSWORD=<strong-password>` (legacy `DEFAULT_ADMIN_*` names are also supported)
     - `SEED_DEMO_DATA=true` (optional for initial demo seeding)

2. **Full Production + SRE Practice Architecture (Recommended for Real SRE):**
   - **Frontend (Static CDN):** Vercel (serving `frontend/`, setting `API_BASE_URL` in `frontend/js/config.js` to your backend domain) — OR served directly by Nginx.
   - **Backend (Long-Lived Containers):** Render, Railway, Fly.io, AWS EC2, or Kubernetes (`Dockerfile` + `docker-compose.yml` or `kubernetes/`).
   - **Database:** Managed PostgreSQL (Neon / AWS RDS / Supabase) or stateful PostgreSQL container with `postgres_data` volume.
   - **Observability Stack:** Prometheus + Grafana + Loki + Promtail running alongside FastAPI on AWS EC2 (`docker-compose.yml`) or Kubernetes.

---

## 2. External PostgreSQL Setup (e.g., Neon Free Tier)

1. Create a PostgreSQL database in Neon (or Supabase / RDS).
2. Copy the connection string (`postgresql://user:pass@ep-xxx.neon.tech/neondb?sslmode=require`).
3. Run Alembic migrations and initialize the admin account from your local machine against the remote database:
   ```powershell
   $env:DATABASE_URL="postgresql+psycopg://user:pass@ep-xxx.neon.tech/neondb?sslmode=require"
   $env:ADMIN_USERNAME="admin"
   $env:ADMIN_EMAIL="admin@edupulse.edu"
   $env:ADMIN_PASSWORD="REPLACE_WITH_STRONG_PASSWORD"
   .\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
   .\.venv\Scripts\python.exe scripts\init_admin.py
   ```
4. Add `DATABASE_URL` and `SECRET_KEY` in **Vercel Project Settings -> Environment Variables** and redeploy.
5. Verify readiness at `https://<your-vercel-domain>/ready` (`{"status": "ready", "checks": {"database": "connected", "security": "ok"}}`).
