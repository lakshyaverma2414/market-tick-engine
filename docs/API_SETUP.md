# 🔑 Angel One API Setup Guide

Step-by-step guide to get your Angel One API credentials.

## Prerequisites

- Active Angel One trading account
- Verified email and mobile number
- PAN card linked

## Step 1: Access Smart API Portal

1. Go to: https://smartapi.angelbroking.com/
2. Click "Login" or "Sign Up"
3. Login with your Angel One credentials

## Step 2: Create API Key

1. After login, go to "My API"
2. Click "Create New API Key"
3. Fill in details:
   - **App Name**: Market Data Collector
   - **Redirect URL**: http://localhost (not used)
   - **Post Back URL**: http://localhost (not used)
4. Click "Create"
5. **Save your API Key** - You'll need this

## Step 3: Enable TOTP

1. In Smart API portal, go to "Settings"
2. Click "Enable TOTP"
3. Scan QR code with Google Authenticator app
4. **Save the TOTP secret** (shown as text below QR code)
5. Enter OTP to confirm

## Step 4: Get Client Code

Your client code is your Angel One trading account ID.

Example: `S57739038` or `AAAE897496`

Find it in:
- Angel One app → Profile
- Trading terminal → Account Info
- Welcome email from Angel One

## Step 5: Get PIN

This is your 4-digit trading PIN (MPIN).

If you forgot:
1. Angel One app → Profile → Reset PIN
2. Follow OTP verification

## Step 6: Update credentials.py

```python
# Angel One API Credentials
apiKey = 'YOUR_API_KEY_HERE'          # From Step 2
totp = 'YOUR_TOTP_SECRET_HERE'        # From Step 3
client_code = 'YOUR_CLIENT_CODE_HERE' # From Step 4
pin = 'YOUR_PIN_HERE'                 # From Step 5
```

## Step 7: Get Token Lists

### Option 1: Download Master File

```bash
curl -o scrip_master.json https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json
```

### Option 2: Search Manually

1. Go to: https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json
2. Search for your desired options
3. Copy token values

### Example: Bank Nifty Options

Search for:
- `"name": "BANKNIFTY"`
- `"exch_seg": "NFO"`
- `"instrumenttype": "OPTIDX"`

Copy the `token` field values.

## Step 8: Update Token Lists

```python
# Bank Nifty option tokens
List1 = ['51278', '51279', '51280', ...]  # CE tokens
List2 = ['51499', '51500', '51501', ...]  # PE tokens
List3 = []  # Additional tokens if needed
```

## Step 9: Update Expiry Dates

Check current expiry dates:
- Bank Nifty: Weekly (every Wednesday)
- Nifty: Weekly (every Thursday)

```python
CURRENT_EXPIRIES = ['02JAN2026', '09JAN2026']
```

Format: `DDMMMYYYY` (e.g., `02JAN2026`)

## Step 10: Test Configuration

```bash
cd market-data-collector
python -c "
import sys
sys.path.insert(0, 'config')
import credentials
print('API Key:', credentials.apiKey[:5] + '...')
print('Client Code:', credentials.client_code)
print('Tokens:', len(credentials.token_list1))
print('✅ Configuration loaded successfully!')
"
```

## Security Best Practices

### DO:
- ✅ Keep credentials.py secure
- ✅ Use strong PIN
- ✅ Enable 2FA on Angel One account
- ✅ Rotate API keys regularly
- ✅ Monitor API usage
- ✅ Use separate API key for each app

### DON'T:
- ❌ Share API keys publicly
- ❌ Commit credentials to Git
- ❌ Use same PIN everywhere
- ❌ Share TOTP secret
- ❌ Exceed API rate limits

## API Rate Limits

Angel One API limits:
- **WebSocket**: 3 connections per user
- **REST API**: 10 requests/second
- **Token Limit**: 500 tokens per WebSocket

Our system respects these limits:
- Uses 2 WebSocket connections (for 82 tokens)
- Greeks API: 1 request/second
- Auto-reconnects on disconnection

## Troubleshooting

### Invalid API Key
- Verify API key is correct
- Check if API key is active
- Regenerate if needed

### TOTP Error
- Verify TOTP secret is correct
- Check system time is synced
- Try regenerating TOTP

### Invalid Client Code
- Check format (e.g., `S57739038`)
- Verify it matches your trading account
- Contact Angel One support

### Authentication Failed
- Verify all credentials
- Check if account is active
- Ensure trading is enabled
- Check if API access is enabled

### Token Not Found
- Verify token from master file
- Check if contract is active
- Update token lists weekly

## API Documentation

Official docs: https://smartapi.angelbroking.com/docs

Key endpoints used:
- `/rest/auth/angelbroking/user/v1/loginByPassword` - Login
- `/rest/auth/angelbroking/jwt/v1/generateTokens` - Token refresh
- `/rest/secure/angelbroking/order/v1/logout` - Logout
- `/rest/secure/angelbroking/marketData/v1/optionGreek` - Greeks
- WebSocket: `wss://smartapisocket.angelone.in/smart-stream`

## Support

### Angel One Support
- Email: support@angelbroking.com
- Phone: 1800-209-9191
- Portal: https://smartapi.angelbroking.com/support

### Common Issues
- API key issues → Regenerate key
- TOTP issues → Reset TOTP
- Rate limit → Reduce requests
- Token errors → Update master file

---

**Your API is ready! 🎉**

Next: [OneSignal Setup](ONESIGNAL_SETUP.md)
