# 🚀 Quick Start Guide

Get your Market Data Collector running in 10 minutes!

## Prerequisites

- ✅ Docker installed on your VM
- ✅ Angel One trading account
- ✅ OneSignal account (free)
- ✅ Android phone (for notifications)

## Step 1: Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/market-data-collector.git
cd market-data-collector
```

## Step 2: Configure Credentials

```bash
# Copy example config
cp config/credentials.py.example config/credentials.py

# Edit with your details
nano config/credentials.py
```

Update these values:

```python
apiKey = 'YOUR_API_KEY'
totp = 'YOUR_TOTP_SECRET'
client_code = 'YOUR_CLIENT_CODE'
pin = 'YOUR_PIN'

ONESIGNAL_APP_ID = "YOUR_APP_ID"
ONESIGNAL_API_KEY = "YOUR_API_KEY"

CURRENT_EXPIRIES = ['02JAN2026']  # Update weekly
```

## Step 3: Deploy Docker Container

```bash
cd docker
docker-compose up -d
```

## Step 4: Verify Deployment

```bash
# Check container status
docker ps

# View logs
docker logs -f market-data-collector

# Check health
docker inspect --format='{{.State.Health.Status}}' market-data-collector
```

## Step 5: Install Android App

1. Download APK: `android-app/releases/TickDataAlerts-v1.0.apk`
2. Transfer to phone
3. Install and grant permissions
4. Open app once

## Step 6: Monitor

```bash
# Live logs
docker logs -f market-data-collector

# Check data files
ls -lh data/tick_data/$(date +%Y%m%d)/
ls -lh data/greeks_data/
```

## What Happens Next?

### Today (if before 08:30 AM)
- 08:30 AM: Token refresh
- 09:15 AM: Data collection starts
- 03:30 PM: Data collection stops

### Today (if after 08:30 AM)
- System sleeps until tomorrow 08:30 AM
- You'll see "Market CLOSED - waiting..." in logs

### Tomorrow
- Automatic token refresh at 08:30 AM
- Automatic data collection 09:15 AM - 03:30 PM

## Verify It's Working

### Check 1: Container Running
```bash
docker ps | grep market-data-collector
```
Should show: `Up X minutes (healthy)`

### Check 2: Logs Show Activity
```bash
docker logs market-data-collector --tail 20
```
Should show: Token refresh or "waiting for market hours"

### Check 3: Data Files Created
```bash
ls data/tick_data/$(date +%Y%m%d)/ 2>/dev/null || echo "Waiting for market hours"
```

### Check 4: Notifications Received
Open Android app - you should see initialization message

## Common Issues

### Container won't start
```bash
# Check logs
docker logs market-data-collector

# Common fix: permissions
chmod -R 755 data/ logs/
```

### No data being collected
- Check if market is open (Mon-Fri, 09:15-15:30 IST)
- Verify JWT token: `cat config/jwt.json`
- Check credentials are correct

### No notifications
- Open Android app once
- Check OneSignal App ID matches
- Grant notification permissions

## Next Steps

- Read [Deployment Guide](DEPLOYMENT_GUIDE.md) for production setup
- See [Troubleshooting](TROUBLESHOOTING.md) for common issues
- Check [API Setup](API_SETUP.md) for Angel One configuration

## Need Help?

- Check logs: `docker logs -f market-data-collector`
- See [Troubleshooting Guide](TROUBLESHOOTING.md)
- Open GitHub issue

---

**You're all set! 🎉**

The system will automatically:
- Refresh tokens daily at 08:30 AM
- Collect data during market hours
- Store data in date-wise folders
- Send notifications to your phone
- Recover from errors automatically
