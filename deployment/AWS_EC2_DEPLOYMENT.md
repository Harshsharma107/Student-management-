# AWS EC2 Secure Deployment Guide

Step-by-step instructions to deploy EduPulse SMS + SRE Monitoring Stack on an AWS EC2 Ubuntu 24.04 instance.

---

## 1. Provision Infrastructure (Optional Terraform)
You can provision the VPC, Security Group, and Ubuntu EC2 host automatically using [terraform/](../terraform/):
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars and set ssh_cidr to YOUR public IP (e.g. "203.0.113.5/32")
terraform init
terraform apply
```

---

## 2. Initial Linux Server Hardening

SSH into your EC2 instance:
```bash
ssh -i /path/to/your-key.pem ubuntu@<EC2_PUBLIC_IP>
```

Verify Docker and firewall:
```bash
docker --version
docker compose version

# Restrict open ports at OS level as well
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
# Only open 3000 (Grafana) & 9090 (Prometheus) to your own IP or via SSH tunnel!
sudo ufw enable
```

---

## 3. Configure Secrets via Environment Variables (`.env`)

Never hardcode secrets in Git or Dockerfiles. On the EC2 host:
```bash
git clone <YOUR_GITHUB_REPO_URL> /opt/edupulse
cd /opt/edupulse
cp .env.example .env
```

Generate strong random values and edit `.env`:
```bash
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(32))"
nano .env
```
Set:
- `APP_ENV=production`
- `DEBUG=false`
- `SECRET_KEY=<generated-32-byte-secret>`
- `POSTGRES_PASSWORD=<strong-db-password>`
- `DEFAULT_ADMIN_PASSWORD=<strong-admin-password>`
- `GRAFANA_ADMIN_PASSWORD=<strong-grafana-password>`
- `ALLOWED_ORIGINS=http://<EC2_PUBLIC_IP>,https://your-domain.com`

Lock down `.env` file permissions:
```bash
chmod 600 .env
```

---

## 4. Launch & Verify the Stack

```bash
docker compose up -d --build
docker compose ps
./scripts/check_health.sh http://localhost
```

For Grafana/Prometheus access without exposing ports `3000`/`9090` to the internet, use an **SSH tunnel**:
```bash
ssh -i your-key.pem -L 3000:localhost:3000 -L 9090:localhost:9090 ubuntu@<EC2_PUBLIC_IP>
```
Then visit `http://localhost:3000` (Grafana) and `http://localhost:9090` (Prometheus) securely from your laptop!
