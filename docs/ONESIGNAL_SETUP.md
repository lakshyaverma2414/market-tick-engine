# 🔔 OneSignal Setup Guide

Setup push notifications for your Market Data Collector.

## Why OneSignal?

- ✅ Free tier (up to 10,000 subscribers)
- ✅ Easy integration
- ✅ Reliable delivery
- ✅ Cross-platform support
- ✅ No credit card required

## Step 1: Create Account

1. Go to: https://onesignal.com/
2. Click "Get Started Free"
3. Sign up with email or Google
4. Verify your email

## Step 2: Create New App

1. After login, click "New App/Website"
2. Enter app name: "Market Data Collector"
3. Select platform: "Google Android"
4. Click "Next"

## Step 3: Configure Android

### Option A: Use Existing App (Recommended)

If using our pre-built APK:

1. Skip Firebase setup
2. Click "I don't have a Firebase project"
3. OneSignal will create one for you
4. Download `google-services.json`
5. **Save your App ID** (shown on dashboard)

### Option B: Custom Firebase Project

If building your own app:

1. Go to: https://console.firebase.google.com/
2. Create new project
3. Add Android app
4. Package name: `com.e.tickdataalerts`
5. Download `google-services.json`
6. In OneSignal, upload `google-services.json`

## Step 4: Get API Credentials

1. In OneSignal dashboard, click "Settings"
2. Go to "Keys & IDs"
3. Copy:
   - **OneSignal App ID** (e.g., `bdb9ea2c-9740-46ee-b458-e1434167b9e1`)
   - **REST API Key** (e.g., `os_v2_app_xw46ulexibdo5ncy4fbucz5z4f6zmwbpic6ekdevnukz3ntvlrw7...`)

## Step 5: Update credentials.py

```python
# OneSignal Configuration
ONESIGNAL_APP_ID = "bdb9ea2c-9740-46ee-b458-e1434167b9e1"
ONESIGNAL_API_KEY = "os_v2_app_xw46ulexibdo5ncy4fbucz5z4f6zmwbpic6ekdevnukz3ntvlrw7..."
```

## Step 6: Test Notification

### From OneSignal Dashboard

1. Go to "Messages" → "New Push"
2. Enter message: "Test notification"
3. Select "Send to All Subscribers"
4. Click "Send Message"

### From Command Line

```bash
curl -X POST https://onesignal.com/api/v1/notifications \
  -H "Content-Type: application/json" \
  -H "Authorization: Basic YOUR_API_KEY" \
  -d '{
    "app_id": "YOUR_APP_ID",
    "included_segments": ["All"],
    "contents": {"en": "Test from Market Data Collector"}
  }'
```

## Step 7: Install Android App

1. Download APK: `android-app/releases/TickDataAlerts-v1.0.apk`
2. Install on your phone
3. Grant notification permissions
4. Open app once to register

## Step 8: Verify Subscription

1. In OneSignal dashboard, go to "Audience"
2. You should see 1 subscriber
3. Click on subscriber to see details

## Notification Types

Your system will send:

### Daily Notifications
- **08:30 AM** - Token refresh started
- **09:15 AM** - Data collection started
- **03:30 PM** - Data collection stopped

### Status Updates
- Every 2 hours during market hours
- Includes cycle count and records saved

### Error Alerts
- Authentication failures
- API errors
- Circuit breaker triggered
- Container health issues

## Customizing Notifications

Edit notification messages in Python files:

### scheduler.py
```python
send_notification("Custom Title", "Custom message")
```

### greeks.py
```python
send_notification("Greeks Status", f"Collected {count} records")
```

### tick_50_per_data.py
```python
send_notification("Tick Data", "WebSocket connected")
```

## Advanced Configuration

### Segments

Create user segments in OneSignal:

1. Dashboard → Audience → Segments
2. Create segment (e.g., "Admins", "Traders")
3. Update code to target specific segments:

```python
payload = {
    "app_id": credentials.APP_ID,
    "included_segments": ["Admins"],  # Instead of ["All"]
    "contents": {"en": message}
}
```

### Scheduled Notifications

```python
import time
payload = {
    "app_id": credentials.APP_ID,
    "included_segments": ["All"],
    "contents": {"en": "Market opens in 15 minutes"},
    "send_after": "2026-01-02 09:00:00 GMT+0530"
}
```

### Rich Notifications

```python
payload = {
    "app_id": credentials.APP_ID,
    "included_segments": ["All"],
    "headings": {"en": "Market Data Alert"},
    "contents": {"en": "Data collection completed"},
    "big_picture": "https://example.com/chart.png",
    "url": "https://example.com/dashboard"
}
```

## Troubleshooting

### Not receiving notifications?

1. **Check subscription**
   - OneSignal dashboard → Audience
   - Should show 1+ subscribers

2. **Check app permissions**
   - Android Settings → Apps → TickDataAlerts
   - Notifications should be enabled

3. **Check battery optimization**
   - Android Settings → Battery
   - Disable optimization for TickDataAlerts

4. **Open app once**
   - App must be opened once to register
   - Check for "Close the app and reopen" message

5. **Verify API keys**
   - Check App ID matches in both app and server
   - Verify API key is correct

### Notifications delayed?

- OneSignal free tier may have slight delays
- Check internet connection
- Verify phone is not in Do Not Disturb mode

### App crashes?

- Check Android version (7.0+ required)
- Reinstall app
- Check logcat for errors

## API Rate Limits

OneSignal free tier:
- ✅ 10,000 subscribers
- ✅ Unlimited notifications
- ✅ 30 days data retention

No rate limits for our use case!

## Security

### Best Practices
- ✅ Keep API key secure
- ✅ Don't commit to Git
- ✅ Use environment variables
- ✅ Rotate keys if compromised

### API Key Permissions
- REST API Key: Server-side only
- Never expose in client code
- Use in backend/Docker only

## Monitoring

### OneSignal Dashboard

Track:
- Delivery rate
- Click rate
- Subscriber count
- Notification history

### Logs

Check notification status in logs:

```bash
docker logs market-data-collector | grep "notification"
```

## Alternative: Firebase Cloud Messaging

If you prefer FCM over OneSignal:

1. Use Firebase directly
2. Update `notification_manager.py`
3. Use FCM API instead of OneSignal

## Support

### OneSignal Support
- Docs: https://documentation.onesignal.com/
- Support: https://onesignal.com/support
- Community: https://github.com/OneSignal

### Common Issues
- Subscription issues → Reinstall app
- Delivery issues → Check dashboard
- API errors → Verify credentials

---

**Your notifications are ready! 🎉**

Next: [Quick Start Guide](QUICK_START.md)
