# Linux Server Management & Monitoring Guide

A beginner-friendly reference for operating EduPulse on Ubuntu/Debian Linux servers.

---

## 1. Server & Service Management (`systemd`)

When running natively with Uvicorn/Nginx (outside Docker) or managing Docker itself:

```bash
# Check Docker & Nginx service status
sudo systemctl status docker nginx

# Start, stop, or restart services
sudo systemctl restart nginx
sudo systemctl enable docker nginx   # Auto-start on boot

# Inspect system & service logs with journalctl
sudo journalctl -u nginx -n 100 --no-pager
sudo journalctl -u docker -f
```

### Example `systemd` Unit for FastAPI (`/etc/systemd/system/edupulse.service`)
```ini
[Unit]
Description=EduPulse Student Management API
After=network.target postgresql.service

[Service]
User=ubuntu
WorkingDirectory=/opt/edupulse
EnvironmentFile=/opt/edupulse/.env
Environment="PYTHONPATH=/opt/edupulse/backend"
ExecStart=/opt/edupulse/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

---

## 2. Process Monitoring

```bash
# Live interactive CPU/RAM monitor
top
# (Optional nicer UI: sudo apt install htop && htop)

# Find Python / Uvicorn / Postgres processes
ps aux | grep -E "uvicorn|postgres|nginx"

# Top 10 processes by Memory and CPU
ps aux --sort=-%mem | head -n 10
ps aux --sort=-%cpu | head -n 10

# Check which process is listening on ports 80, 8000, 5432
sudo ss -tulnp | grep -E "80|8000|5432"
```

---

## 3. Disk & Memory Monitoring

```bash
# Filesystem disk space usage (human-readable)
df -h

# Find largest directories under /var or project folder
du -sh /var/log/* /var/lib/docker/* 2>/dev/null

# RAM and Swap usage
free -h

# Virtual memory / CPU / IO statistics every 2 seconds (5 samples)
vmstat 2 5
```

---

## 4. Firewall & Security Basics (`ufw`)

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
sudo ufw status verbose
```
Only expose ports `80`/`443` publicly; keep PostgreSQL (`5432`) and internal app port (`8000`) bound to private interfaces or Docker networks.
