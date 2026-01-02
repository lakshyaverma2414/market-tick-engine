# 📊 Market Data Collector

Automated Indian stock market data collection system with Docker deployment and Android push notifications.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9-blue.svg)
![Docker](https://img.shields.io/badge/docker-ready-brightgreen.svg)

## 🚀 Features

- **Real-time Tick Data Collection** - WebSocket-based live market data
- **Option Greeks Collection** - Delta, Gamma, Theta, Vega, Implied Volatility
- **Automated Token Management** - Daily JWT token refresh at 08:30 AM IST
- **Market Hours Detection** - Operates only during market hours (Mon-Fri, 09:15-15:30 IST)
- **Date-wise Storage** - Separate folders for each trading day
- **Push Notifications** - Android app for real-time alerts
- **Auto-recovery** - Automatic reconnection and error handling
- **Health Monitoring** - Built-in health checks and status updates

## 📱 System Components

### 1. Docker Container (Cloud VM)
- Runs 24/7 on GCP/AWS/Azure
- Collects data during market hours
- Stores data in date-wise CSV files

### 2. Android App
- Receives push notifications
- System status updates
- Error alerts

## 🛠️ Prerequisites

- Docker installed on your VM
- Angel One trading account with API access
- OneSignal account (free tier works)
- Android phone (for notifications)

## 📦 Quick Installation

### Step 1: Clone Repository
```bash
git clone https://github.com/YOUR_USERNAME/market-data-collector.git
cd market-data-collector
```

### Step 2: Configure Credentials
```bash
# Copy example config
cp config/credentials.py.example config/credentials.py

# Edit with your API keys
nano config/credentials.py
```

### Step 3: Deploy Docker Container
```bash
cd docker
docker-compose up -d
```

### Step 4: Install Android App
- Download APK from `android-app/releases/TickDataAlerts-v1.0.apk`
- Install on your Android phone
- Grant notification permissions

### Step 5: Monitor
```bash
# View live logs
docker logs -f market-data-collector

# Check health
docker ps
```

## 📊 Data Output Structure

```
data/
├── tick_data/
│   └── 20260102/              # Date-wise folders
│       ├── 51278.csv          # Token-wise tick data
│       ├── 51279.csv
│       └── ltp_of_bank_nifty.csv
│
└── greeks_data/
    └── greeks_data_banknifty/
        └── 20260102_options_greeks_02JAN2026/
            ├── calls/
            │   ├── 50000_CE.csv
            │   └── 50100_CE.csv
            └── puts/
                ├── 50000_PE.csv
                └── 50100_PE.csv
```

## ⏰ Daily Schedule

| Time | Action |
|------|--------|
| 08:30 AM IST | JWT token refresh |
| 09:15 AM IST | Market opens - Start data collection |
| 09:15 AM - 03:30 PM | Continuous data collection |
| 03:30 PM IST | Market closes - Stop collection |
| Weekends | System sleeps until Monday |

## 📖 Documentation

- [Quick Start Guide](docs/QUICK_START.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [API Setup Guide](docs/API_SETUP.md)
- [OneSignal Setup](docs/ONESIGNAL_SETUP.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Architecture](docs/ARCHITECTURE.md)

## 🔧 Configuration

### Angel One API
Get your API credentials from Angel One:
1. Login to Angel One
2. Go to API section
3. Generate API key, TOTP secret
4. Update `config/credentials.py`

### Token Lists
Update token lists in `config/credentials.py`:
```python
List1 = ['51278', '51279', '51280', ...]  # Your option tokens
List2 = ['51499', '51500', '51501', ...]
CURRENT_EXPIRIES = ['02JAN2026']  # Update weekly
```

### OneSignal Notifications
1. Create free account at [OneSignal.com](https://onesignal.com)
2. Create new app
3. Get App ID and API Key
4. Update `config/credentials.py`

## 🐛 Troubleshooting

### Container won't start
```bash
docker logs market-data-collector
```

### No data being collected
```bash
# Check if market is open
date

# Verify JWT token exists
ls -la config/jwt.json

# Check logs
docker exec market-data-collector cat /app/logs/scheduler.log
```

### Permission errors
```bash
chmod -R 755 data/ logs/
```

See [Troubleshooting Guide](docs/TROUBLESHOOTING.md) for more solutions.

## 📱 Android App

### Installation
1. Download APK: `android-app/releases/TickDataAlerts-v1.0.apk`
2. Enable "Install from unknown sources"
3. Install APK
4. Grant notification permissions
5. Open app once to initialize

### Building from Source
```bash
cd android-app
./gradlew assembleRelease
```

## 🔒 Security

- **Never commit** `credentials.py` with real API keys
- Keep `jwt.json` secure
- Use `.env` files for sensitive data
- Rotate API keys regularly
- Monitor API usage

## 📊 System Architecture

```
┌─────────────────────────────────────────┐
│         GCP/AWS/Azure VM                │
│  ┌───────────────────────────────────┐  │
│  │   Docker Container                │  │
│  │  ┌─────────────────────────────┐  │  │
│  │  │   scheduler.py (Master)     │  │  │
│  │  │         ↓                    │  │  │
│  │  │  ┌──────────────────────┐   │  │  │
│  │  │  │ token_manager.py     │   │  │  │
│  │  │  │ (08:30 AM daily)     │   │  │  │
│  │  │  └──────────────────────┘   │  │  │
│  │  │         ↓                    │  │  │
│  │  │  ┌──────────────────────┐   │  │  │
│  │  │  │ tick_50_per_data.py  │   │  │  │
│  │  │  │ (WebSocket)          │   │  │  │
│  │  │  └──────────────────────┘   │  │  │
│  │  │         ↓                    │  │  │
│  │  │  ┌──────────────────────┐   │  │  │
│  │  │  │ greeks.py            │   │  │  │
│  │  │  │ (REST API)           │   │  │  │
│  │  │  └──────────────────────┘   │  │  │
│  │  └─────────────────────────────┘  │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
              ↓
        OneSignal Cloud
              ↓
     ┌─────────────────┐
     │  Android Phone  │
     │  (Notifications)│
     └─────────────────┘
```

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This software is for educational purposes only. Use at your own risk. The authors are not responsible for any financial losses incurred while using this software.

## 🙏 Acknowledgments

- Angel One for API access
- OneSignal for push notifications
- Docker community

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/YOUR_USERNAME/market-data-collector/issues)
- **Discussions**: [GitHub Discussions](https://github.com/YOUR_USERNAME/market-data-collector/discussions)

## 🌟 Star History

If this project helped you, please give it a ⭐!

---

**Made with ❤️ for Indian stock market traders**
