#!/usr/bin/env bash
# Read-only Linux system & container diagnostics for SRE troubleshooting

echo "=== Host Uptime & Load Average ==="
uptime

echo ""
echo "=== Memory Usage (free -h) ==="
free -h

echo ""
echo "=== Disk Usage (df -h) ==="
df -h /

echo ""
echo "=== Top CPU & Memory Processes ==="
ps aux --sort=-%cpu | head -n 10

echo ""
echo "=== Listening TCP Ports ==="
ss -tulnp 2>/dev/null || netstat -tuln

if command -v docker >/dev/null 2>&1; then
  echo ""
  echo "=== Docker Container Stats ==="
  docker stats --no-stream
fi
