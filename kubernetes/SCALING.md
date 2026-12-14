# Kubernetes Deployment & Scaling Guide

Manifests in this folder deploy EduPulse onto any Kubernetes cluster (`minikube`, `kind`, `k3s`, or EKS):

1. `namespace.yaml` — Isolates resources in the `edupulse-sms` namespace.
2. `configmap-secret.yaml` — Non-sensitive config (`ConfigMap`) and secret template (`Secret`).
3. `postgres.yaml` — `StatefulSet` with a `5Gi` `PersistentVolumeClaim` and headless `Service`.
4. `app-deployment.yaml` — FastAPI `Deployment` with:
   - `livenessProbe`: `GET /health`
   - `readinessProbe`: `GET /ready`
   - Resource requests (`100m` CPU / `192Mi` RAM) & limits (`500m` CPU / `512Mi` RAM)
5. `ingress-hpa.yaml` — Nginx `Ingress` and `HorizontalPodAutoscaler` (`minReplicas: 2`, `maxReplicas: 6`, target 70% CPU).

---

## Deploy & Create Real Secrets Safely

```bash
kubectl apply -f kubernetes/namespace.yaml

# Create real secrets from CLI instead of committing plaintext secrets
kubectl create secret generic edupulse-secrets -n edupulse-sms \
  --from-literal=SECRET_KEY="$(openssl rand -base64 32)" \
  --from-literal=POSTGRES_DB="student_management" \
  --from-literal=POSTGRES_USER="sms_user" \
  --from-literal=POSTGRES_PASSWORD="REPLACE_WITH_STRONG_PASSWORD" \
  --from-literal=DATABASE_URL="postgresql+psycopg://sms_user:REPLACE_WITH_STRONG_PASSWORD@postgres:5432/student_management" \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl apply -f kubernetes/postgres.yaml
kubectl apply -f kubernetes/app-deployment.yaml
kubectl apply -f kubernetes/ingress-hpa.yaml
```

---

## Scaling Operations

### Manual Horizontal Scaling
```bash
kubectl scale deployment/edupulse-api --replicas=4 -n edupulse-sms
kubectl get pods -n edupulse-sms -w
```

### Automatic Scaling (HPA)
Check HPA metrics (requires `metrics-server` enabled in your cluster):
```bash
kubectl get hpa -n edupulse-sms
kubectl describe hpa edupulse-api-hpa -n edupulse-sms
```

### Zero-Downtime Rollout & Rollback
```bash
kubectl rollout status deployment/edupulse-api -n edupulse-sms
kubectl rollout undo deployment/edupulse-api -n edupulse-sms
```
