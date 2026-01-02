# 🐛 Troubleshooting Guide

Common issues and solutions for Market Data Collector.

## Quick Diagnostics

Run these commands first:

```bash
# Check container status
docker ps -a | grep market-data-collector

# Check logs
docker logs market-data-collector --tail 50

# Check health
docker inspect --format='{{.State.Health.Status}}' market-data-collector

# Check disk space
df -h

# Check if market is open
TZ=Asia/Kolkata date
```

## Container Issues

### Container won't start

**Symptoms**: `docker ps` shows no container

**Solutions**:

```bash
# Check logs for errors
docker logs market-data-collector

# Common fix: Remove and recreate
docker rm market-data-collector
cd docker
docker-compose up -d

# Check permissions
ls -la data/ logs/ config/
chmod -R 755 data/ logs/
```

### Container keeps restarting

**Symptoms**: Container status shows "Restarting"

**Solutions**:

```bash
# Check why it's failing
docker logs market-data-collector --tail 100

# Common causes:
# 1. Missing credentials.py
ls -la config/credentials.py

# 2. Invalid credentials
# Edit and fix config/credentials.py

# 3. Permission errors
chmod 644 config/credentials.py
```

### Container is unhealthy

**Symptoms**: Health status shows "unhealthy"

**Solutions**:

```bash
# Check what health check is failing
docker inspect market-data-collector | grep -A 10 Health

# Health check looks for tick_data_health.json
ls -la data/tick_data_health.json

# If missing, restart container
docker restart market-data-collector
```

## Data Collection Issues

### No data being collected

**Symptoms**: Empty data folders

**Check 1: Market Hours**
```bash
# Current time in IST
TZ=Asia/Kolkata date

# Market hours: Mon-Fri, 09:15-15:30 IST
# If outside hours, system is sleeping (normal)
```

**Check 2: JWT Token**
```bash
# Token should exist
cat config/jwt.json

# If missing, wait for 08:30 AM or run manually:
docker exec market-data-collector python /app/src/token_manager.py
```

**Check 3: Collectors Running**
```bash
# Check if processes are running
docker exec market-data-collector pgrep -af "tick_50_per_data\|greeks"

# If not running, check logs
docker exec market-data-collector cat /app/logs/scheduler.log
```

### Tick data not updating

**Symptoms**: CSV files exist but not growing

**Solutions**:

```bash
# Check WebSocket connection
docker logs market-data-collector | grep -i "websocket\|connected"

# Check for errors
docker logs market-data-collector | grep -i "error\|exception"

# Restart container
docker restart market-data-collector
```

### Greeks data not collecting

**Symptoms**: No greeks_data folders

**Solutions**:

```bash
# Check greeks collector logs
docker exec market-data-collector cat /app/logs/greeks_collector.log

# Common issue: Missing CURRENT_EXPIRIES
grep CURRENT_EXPIRIES config/credentials.py

# Should show: CURRENT_EXPIRIES = ['02JAN2026']
# If missing, add it and restart
```

### Data files have wrong timestamps

**Symptoms**: Files show UTC instead of IST

**Solutions**:

```bash
# Check container timezone
docker exec market-data-collector date

# Should show IST time
# If not, recreate container with TZ env:
docker-compose down
docker-compose up -d
```

## Authentication Issues

### Invalid API Key

**Error**: `Authentication failed` or `Invalid API key`

**Solutions**:

1. Verify API key in credentials.py
2. Check if API key is active in Angel One portal
3. Regenerate API key if needed
4. Update credentials.py and restart

### TOTP Error

**Error**: `Invalid TOTP` or `OTP mismatch`

**Solutions**:

```bash
# Test TOTP generation
docker exec market-data-collector python -c "
import sys
sys.path.insert(0, '/app/config')
import credentials
import pyotp
print('TOTP:', pyotp.TOTP(credentials.totp).now())
"

# If wrong, verify TOTP secret in credentials.py
# Regenerate TOTP in Angel One portal if needed
```

### Session Expired

**Error**: `Session expired` or `Token invalid`

**Solutions**:

```bash
# Manually refresh token
docker exec market-data-collector python /app/src/token_manager.py

# Check if jwt.json was created
cat config/jwt.json

# If still failing, check credentials
```

## Performance Issues

### High CPU usage

**Symptoms**: `docker stats` shows >80% CPU

**Solutions**:

```bash
# Check what's using CPU
docker exec market-data-collector top -bn1

# Common cause: Too many tokens
# Reduce token lists in credentials.py

# Restart container
docker restart market-data-collector
```

### High memory usage

**Symptoms**: Container using >500MB RAM

**Solutions**:

```bash
# Check memory usage
docker stats market-data-collector --no-stream

# Restart to clear memory
docker restart market-data-collector

# If persistent, check for memory leaks in logs
```

### Disk full

**Symptoms**: `No space left on device`

**Solutions**:

```bash
# Check disk usage
df -h
du -sh data/*

# Clean old data (older than 30 days)
find data/tick_data -type d -mtime +30 -exec rm -rf {} \;
find data/greeks_data -type d -mtime +30 -exec rm -rf {} \;

# Clean Docker
docker system prune -a
```

## Network Issues

### WebSocket connection failed

**Error**: `WebSocket connection error` or `Connection refused`

**Solutions**:

```bash
# Check internet connectivity
ping -c 3 8.8.8.8

# Check Angel One API status
curl -I https://smartapi.angelbroking.com

# Check firewall rules
# Ensure outbound connections allowed

# Restart container
docker restart market-data-collector
```

### API rate limit exceeded

**Error**: `Rate limit exceeded` or `Too many requests`

**Solutions**:

```bash
# Check request frequency in logs
docker logs market-data-collector | grep -i "rate\|limit"

# Reduce token count
# Edit credentials.py, reduce List1/List2

# Wait 1 minute and retry
```

## Notification Issues

### Not receiving notifications

**Check 1: OneSignal Config**
```bash
# Verify OneSignal credentials
grep ONESIGNAL config/credentials.py

# Should show valid App ID and API Key
```

**Check 2: Android App**
- Open app once to register
- Grant notification permissions
- Check OneSignal dashboard for subscribers

**Check 3: Test Notification**
```bash
# Send test notification
docker exec market-data-collector python -c "
import sys
sys.path.insert(0, '/app/src')
from notification_manager import send_notification
send_notification('Test', 'Testing notifications')
"
```

### Notifications delayed

**Causes**:
- OneSignal free tier may have delays
- Phone in Do Not Disturb mode
- Battery optimization enabled

**Solutions**:
- Disable battery optimization for app
- Check phone notification settings
- Upgrade OneSignal plan if needed

## Log Analysis

### View all logs

```bash
# Scheduler logs
docker exec market-data-collector cat /app/logs/scheduler.log

# Tick collector logs
docker exec market-data-collector cat /app/logs/tick_collector.log

# Greeks collector logs
docker exec market-data-collector cat /app/logs/greeks_collector.log

# Container logs
docker logs market-data-collector
```

### Search for errors

```bash
# Find all errors
docker logs market-data-collector | grep -i "error\|exception\|failed"

# Find authentication issues
docker logs market-data-collector | grep -i "auth\|token\|login"

# Find connection issues
docker logs market-data-collector | grep -i "connect\|websocket\|timeout"
```

## Recovery Procedures

### Complete Reset

```bash
# Stop and remove container
docker-compose down
docker rm -f market-data-collector

# Clean data (CAUTION: Deletes all data)
rm -rf data/* logs/*

# Rebuild and restart
docker-compose build
docker-compose up -d
```

### Backup Before Reset

```bash
# Backup data
tar -czf backup-$(date +%Y%m%d).tar.gz data/ config/

# Then proceed with reset
```

### Restore from Backup

```bash
# Extract backup
tar -xzf backup-20260102.tar.gz

# Restart container
docker-compose restart
```

## Getting Help

### Before Asking for Help

1. Check this troubleshooting guide
2. Review logs for errors
3. Verify configuration
4. Try restarting container

### When Asking for Help

Include:

```bash
# System info
uname -a
docker --version

# Container status
docker ps -a | grep market-data

# Recent logs
docker logs market-data-collector --tail 100

# Configuration (remove sensitive data)
cat config/credentials.py | grep -v "apiKey\|totp\|pin"
```

### Support Channels

- GitHub Issues: Report bugs
- GitHub Discussions: Ask questions
- Documentation: Check guides

---

**Still having issues? Open a GitHub issue with logs and system info!**
