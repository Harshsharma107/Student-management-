output "ec2_public_ip" {
  description = "Public IP address of the EC2 SRE Lab host"
  value       = aws_instance.sms_host.public_ip
}

output "app_url" {
  description = "Student Management Dashboard URL (via Nginx)"
  value       = "http://${aws_instance.sms_host.public_ip}"
}

output "grafana_url" {
  description = "Grafana Dashboard URL"
  value       = "http://${aws_instance.sms_host.public_ip}:3000"
}

output "prometheus_url" {
  description = "Prometheus UI URL"
  value       = "http://${aws_instance.sms_host.public_ip}:9090"
}
