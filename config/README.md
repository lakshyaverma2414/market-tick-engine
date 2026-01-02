# Configuration Directory

## Setup Instructions

### 1. Create credentials.py

```bash
cp credentials.py.example credentials.py
```

### 2. Edit credentials.py

Fill in your Angel One API credentials:

```python
apiKey = 'YOUR_API_KEY_HERE'
totp = 'YOUR_TOTP_SECRET_HERE'
client_code = 'YOUR_CLIENT_CODE_HERE'
pin = 'YOUR_PIN_HERE'
```

### 3. Get Angel One API Credentials

1. Login to Angel One: https://smartapi.angelbroking.com/
2. Go to API section
3. Generate API Key
4. Enable TOTP and save the secret
5. Note your client code

### 4. Setup OneSignal (Optional but Recommended)

1. Create account: https://onesignal.com/
2. Create new app
3. Get App ID and API Key
4. Update in credentials.py:

```python
ONESIGNAL_APP_ID = "your-app-id"
ONESIGNAL_API_KEY = "your-api-key"
```

### 5. Update Token Lists

Get option tokens from Angel One:
https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json

Update `List1`, `List2`, `List3` with your desired tokens.

### 6. Update Expiry Dates

Update weekly with current option expiry dates:

```python
CURRENT_EXPIRIES = ['02JAN2026', '09JAN2026']
```

## Files

- `credentials.py.example` - Template file (safe to commit)
- `credentials.py` - Your actual credentials (NEVER commit this)
- `jwt.json` - Auto-generated JWT token (created by token_manager.py)

## Security

⚠️ **NEVER commit credentials.py or jwt.json to version control!**

These files are already in `.gitignore`.
