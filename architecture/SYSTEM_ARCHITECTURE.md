# System & SRE Architecture

## 1. High-Level Request & Observability Flow

```mermaid
flowchart LR
    User["Browser (Bootstrap 5 + Chart.js)"] -->|HTTP :80| Nginx["Nginx Reverse Proxy"]
    Nginx -->|Proxy + Request-ID| App["FastAPI App (:8000)"]
    App -->|SQLAlchemy + Alembic| DB[("PostgreSQL 16")]
    App -->|"/metrics"| Prom["Prometheus (:9090)"]
    App -->|"JSON stdout logs"| Promtail["Promtail"]
    Promtail --> Loki["Loki (:3100)"]
    Prom --> Grafana["Grafana (:3000)"]
    Loki --> Grafana
```

---

## 2. Relational Database Schema

```mermaid
erDiagram
    USERS {
        int id PK
        string username UK
        string email UK
        string role
        boolean is_active
    }
    TEACHERS {
        int id PK
        string employee_id UK
        string full_name
        string email UK
        string department
    }
    COURSES {
        int id PK
        string code UK
        string name
        int credits
        int teacher_id FK
    }
    STUDENTS {
        int id PK
        string student_id UK
        string full_name
        string email UK
        int course_id FK
        date admission_date
        string status
    }
    ATTENDANCE {
        int id PK
        int student_id FK
        int course_id FK
        date attendance_date
        string status
    }
    MARKS {
        int id PK
        int student_id FK
        int course_id FK
        string subject_name
        float marks_obtained
        float max_marks
    }

    TEACHERS ||--o{ COURSES : teaches
    COURSES ||--o{ STUDENTS : enrolls
    STUDENTS ||--o{ ATTENDANCE : logs
    COURSES ||--o{ ATTENDANCE : tracks
    STUDENTS ||--o{ MARKS : earns
    COURSES ||--o{ MARKS : assesses
```

---

## 3. Repository Layout

- `frontend/` — Bootstrap 5 SaaS UI (`index.html`, `css/`, `js/`)
- `backend/` — FastAPI application (`app/`), Alembic migrations (`alembic/`), `alembic.ini`
- `tests/` — Pytest integration suite covering auth, CRUD, DB, probes, and error handling
- `docker/` & `Dockerfile` & `docker-compose.yml` — Container build & multi-service orchestration
- `nginx/` — Reverse proxy, caching, timeouts, and JSON access logging
- `monitoring/` — Prometheus scrape & alert rules, Loki & Promtail log pipeline, Grafana dashboards
- `kubernetes/` — Namespace, ConfigMap/Secret templates, Postgres StatefulSet, App Deployment, Ingress, HPA
- `terraform/` — AWS VPC, Security Group, and Ubuntu EC2 Docker host IaC
- `deployment/` — Linux server & AWS EC2 secure deployment guides
- `sre-practice/` — 10 safe hands-on SRE failure/troubleshooting labs
- `scripts/` — Local load testing, health checks, Linux diagnostics, and DB backup utilities
