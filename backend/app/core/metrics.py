"""Prometheus metrics for SRE Golden Signals and domain KPIs."""

from prometheus_client import Counter, Gauge, Histogram, Info

# Application info gauge
APP_INFO = Info("sms_application", "Student Management System application metadata")

# Golden Signal 1 & 2: Traffic & Errors (HTTP Requests)
HTTP_REQUESTS_TOTAL = Counter(
    "sms_http_requests_total",
    "Total number of HTTP requests processed",
    ["method", "endpoint", "status_code"],
)

# Golden Signal 3: Latency
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "sms_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

# Golden Signal 4: Saturation / In-Flight concurrency
HTTP_INFLIGHT_REQUESTS = Gauge(
    "sms_http_inflight_requests",
    "Number of HTTP requests currently being processed",
)

# Readiness / Database dependency health
DB_UP = Gauge(
    "sms_database_up",
    "Database connectivity status (1 = up, 0 = down)",
)

# Business & Security metrics for SRE dashboards
AUTH_LOGIN_ATTEMPTS_TOTAL = Counter(
    "sms_auth_login_attempts_total",
    "Login attempts partitioned by outcome",
    ["outcome"],  # success | failure
)

DOMAIN_STUDENTS_TOTAL = Gauge(
    "sms_students_total",
    "Current number of registered students",
)

DOMAIN_COURSES_TOTAL = Gauge(
    "sms_courses_total",
    "Current number of active courses",
)

DOMAIN_TEACHERS_TOTAL = Gauge(
    "sms_teachers_total",
    "Current number of teachers",
)

DOMAIN_ATTENDANCE_RECORDS_TOTAL = Gauge(
    "sms_attendance_records_total",
    "Total attendance records logged",
)
