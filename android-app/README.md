# TickDataAlerts - Android Notification App

Simple Android app to receive push notifications from the Market Data Collector system.

## 📱 Features

- Receives real-time push notifications
- System status updates
- Error alerts
- Token refresh notifications
- Data collection start/stop alerts

## 📥 Installation

### Option 1: Install Pre-built APK (Easiest)

1. Download APK: `releases/TickDataAlerts-v1.0.apk`
2. Transfer to your Android phone
3. Enable "Install from unknown sources" in Settings
4. Install the APK
5. Grant notification permissions when prompted
6. Open the app once to initialize OneSignal

### Option 2: Build from Source

```bash
cd android-app
./gradlew assembleRelease
```

The APK will be in `app/build/outputs/apk/release/`

## 🔧 Configuration

The app is pre-configured with OneSignal App ID. If you want to use your own OneSignal account:

1. Create OneSignal account: https://onesignal.com/
2. Create new app
3. Update `MainActivity.java`:

```java
OneSignal.initWithContext(this, "YOUR_ONESIGNAL_APP_ID");
```

4. Update `google-services.json` with your Firebase config
5. Rebuild the app

## 📋 Requirements

- Android 7.0 (API 24) or higher
- Internet connection
- Notification permissions

## 🔔 Notification Types

You'll receive notifications for:

- **Token Refresh** - Daily at 08:30 AM IST
- **Collection Started** - When market opens at 09:15 AM
- **Collection Stopped** - When market closes at 03:30 PM
- **System Status** - Every 2 hours during market hours
- **Errors** - When critical errors occur
- **Circuit Breaker** - When API failures exceed threshold

## 🛠️ Development

### Prerequisites

- Android Studio Arctic Fox or later
- JDK 11 or higher
- Android SDK 34

### Build

```bash
./gradlew build
```

### Run

```bash
./gradlew installDebug
```

## 📦 Project Structure

```
android-app/
├── app/
│   ├── src/
│   │   └── main/
│   │       ├── java/com/e/tickdataalerts/
│   │       │   └── MainActivity.java
│   │       ├── res/
│   │       └── AndroidManifest.xml
│   ├── build.gradle
│   └── google-services.json
├── gradle/
├── build.gradle
├── settings.gradle
└── releases/
    └── TickDataAlerts-v1.0.apk
```

## 🔒 Security

- The app only receives notifications
- No sensitive data is stored
- No permissions required except notifications
- Open source - review the code

## 🐛 Troubleshooting

### Not receiving notifications?

1. Check notification permissions in Android Settings
2. Ensure app is not battery optimized
3. Open the app once after installation
4. Check if OneSignal App ID matches in both app and server

### App crashes on startup?

1. Check Android version (must be 7.0+)
2. Clear app data and reinstall
3. Check logcat for errors

## 📄 License

MIT License - See LICENSE file

## 🤝 Contributing

Pull requests welcome!

---

**Made with ❤️ for Indian stock market traders**
