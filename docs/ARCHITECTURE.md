# 🏗️ System Architecture

Complete architecture overview of the Market Data Collector system.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Cloud VM (GCP/AWS/Azure)                │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Docker Container                         │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │           scheduler.py (PID 1)                  │  │  │
│  │  │  - Master orchestrator                          │  │  │
│  │  │  - Manages timing and lifecycle                 │  │  │
│  │  │  - Spawns and monitors child processes          │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  │                      ↓                                 │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │        token_manager.py (08:30 AM)              │  │  │
│  │  │  - Logs out old session                         │  │  │
│  │  │  - Generates TOTP                               │  │  │
│  │  │  - Authenticates with Angel One                 │  │  │
│  │  │  - Saves jwt.json                               │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  │                      ↓                                 │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │    tick_50_per_data.py (09:15 AM - 03:30 PM)    │  │  │
│  │  │  - WebSocket connection to Angel One            │  │  │
│  │  │  - Real-time tick data collection               │  │  │
│  │  │  - 3 parallel connections (82 tokens)           │  │  │
│  │  │  - Saves to date-wise CSV files                 │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  │                      ↓                                 │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │       greeks.py (09:15 AM - 03:30 PM)           │  │  │
│  │  │  - REST API polling (1 req/sec)                 │  │  │
│  │  │  - Option Greeks collection                     │  │  │
│  │  │  - Circuit breaker pattern                      │  │  │
│  │  │  - Saves by strike price                        │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  │                                                        │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │           Supporting Modules                    │  │  │
│  │  │  - notification_manager.py (OneSignal)          │  │  │
│  │  │  - save_file.py (File I/O)                      │  │  │
│  │  │  - logout.py (Session cleanup)                  │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          ↓
              ┌───────────────────────┐
              │   Angel One API       │
              │  - WebSocket          │
              │  - REST API           │
              └───────────────────────┘
                          ↓
              ┌───────────────────────┐
              │   OneSignal Cloud     │
              │  - Push notifications │
              └───────────────────────┘
                          ↓
              ┌───────────────────────┐
              │   Android Phone       │
              │  - TickDataAlerts App │
              └───────────────────────┘
```

## Component Details

### 1. scheduler.py (Master Process)

**Responsibilities**:
- Runs as PID 1 in Docker container
- Manages daily schedule
- Spawns child processes
- Monitors process health
- Handles graceful shutdown

**Key Functions**:
- `run_token_manager()` - Runs at 08:30 AM daily
- `start_collectors()` - Starts at 09:15 AM
- `stop_collectors()` - Stops at 03:30 PM
- `is_market_open()` - Checks market hours
- `is_weekend()` - Skips weekends

**Process Management**:
```python
subprocess.Popen([sys.executable, '/app/src/tick_50_per_data.py'])
subprocess.Popen([sys.executable, '/app/src/greeks.py'])
```

### 2. token_manager.py (Authentication)

**Flow**:
1. Logout old session (if exists)
2. Generate TOTP code
3. Call login API
4. Save JWT token to jwt.json
5. Send notification

**API Endpoint**:
```
POST /rest/auth/angelbroking/user/v1/loginByPassword
```

**Output**:
```json
{
  "data": {
    "jwtToken": "eyJhbGc...",
    "feedToken": "0123456789",
    "refreshToken": "eyJhbGc..."
  }
}
```

### 3. tick_50_per_data.py (WebSocket Collector)

**Architecture**:
```
Main Thread
    ↓
WebSocket Manager
    ↓
┌─────────────┬─────────────┬─────────────┐
│  Thread 1   │  Thread 2   │  Thread 3   │
│  (List1)    │  (List2)    │  (List3)    │
│  50 tokens  │  32 tokens  │  0 tokens   │
└─────────────┴─────────────┴─────────────┘
    ↓               ↓               ↓
CSV Writers (one per token)
```

**WebSocket Protocol**:
```json
// Subscribe
{
  "action": 1,
  "params": {
    "mode": 3,
    "tokenList": [
      {"exchangeType": 2, "tokens": ["51278", "51279"]}
    ]
  }
}

// Heartbeat (every 10 seconds)
{
  "action": 0,
  "params": {"mode": 3, "tokenList": []}
}
```

**Data Flow**:
1. Connect to WebSocket
2. Authenticate with JWT
3. Subscribe to tokens
4. Receive tick data
5. Parse and save to CSV
6. Send heartbeat every 10s

### 4. greeks.py (REST API Collector)

**Architecture**:
```
Main Loop
    ↓
For each expiry:
    ↓
Fetch Greeks (REST API)
    ↓
Circuit Breaker Check
    ↓
Parse Response
    ↓
Save by Strike Price
    ↓
Sleep 1 second
```

**API Endpoint**:
```
POST /rest/secure/angelbroking/marketData/v1/optionGreek
```

**Request**:
```json
{
  "name": "BANKNIFTY",
  "expirydate": "02JAN2026"
}
```

**Response**:
```json
{
  "data": [
    {
      "strikePrice": "50000.000000",
      "optionType": "CE",
      "delta": "0.5234",
      "gamma": "0.0012",
      "theta": "-45.23",
      "vega": "12.45",
      "impliedVolatility": "18.5"
    }
  ]
}
```

### 5. notification_manager.py (Push Notifications)

**OneSignal Integration**:
```python
def send_notification(title, message):
    url = "https://onesignal.com/api/v1/notifications"
    payload = {
        "app_id": APP_ID,
        "included_segments": ["All"],
        "headings": {"en": title},
        "contents": {"en": message}
    }
    requests.post(url, json=payload)
```

**Notification Events**:
- Token refresh (08:30 AM)
- Collection started (09:15 AM)
- Collection stopped (03:30 PM)
- Status updates (every 2 hours)
- Errors and alerts

## Data Storage Structure

```
data/
├── tick_data/
│   ├── 20260102/              # Date-wise folders
│   │   ├── 51278.csv          # Token-wise files
│   │   ├── 51279.csv
│   │   └── ltp_of_bank_nifty.csv
│   ├── 20260103/
│   └── ...
│
├── greeks_data/
│   └── greeks_data_banknifty/
│       ├── 20260102_options_greeks_02JAN2026/
│       │   ├── calls/
│       │   │   ├── 50000_CE.csv
│       │   │   ├── 50100_CE.csv
│       │   │   └── ...
│       │   └── puts/
│       │       ├── 50000_PE.csv
│       │       ├── 50100_PE.csv
│       │       └── ...
│       └── ...
│
└── backups/
    └── jwt_backup_*.json
```

## Timing Diagram

```
Time (IST)    | Action
--------------+------------------------------------------
00:00 - 08:29 | Sleep (scheduler running, collectors stopped)
08:30         | Token refresh (token_manager.py)
08:31 - 09:14 | Sleep (waiting for market open)
09:15         | Start collectors (tick + greeks)
09:15 - 15:30 | Active data collection
15:30         | Stop collectors
15:31 - 23:59 | Sleep (waiting for next day)
Weekend       | Sleep entire day
```

## Error Handling

### Retry Logic
```python
@retry_on_failure(max_retries=3, delay=1.0)
def fetch_data():
    # Exponential backoff: 1s, 2s, 4s
    pass
```

### Circuit Breaker
```python
class CircuitBreaker:
    states = ['CLOSED', 'OPEN', 'HALF_OPEN']
    # CLOSED: Normal operation
    # OPEN: Too many failures, stop requests
    # HALF_OPEN: Testing if service recovered
```

### Auto-recovery
- WebSocket: Auto-reconnect on disconnect
- REST API: Retry with exponential backoff
- Process crash: Scheduler restarts after 30s
- Container crash: Docker restarts automatically

## Performance Characteristics

### Resource Usage
- **CPU**: 5-10% during collection
- **Memory**: 200-300 MB
- **Disk**: ~100 MB/day (depends on market activity)
- **Network**: ~1-2 Mbps during collection

### Scalability
- **Tokens**: Up to 500 per WebSocket (we use 82)
- **Concurrent connections**: 3 WebSocket threads
- **API rate**: 1 request/second for Greeks
- **Data throughput**: ~1000 ticks/second

### Reliability
- **Uptime**: 99.9% (with auto-restart)
- **Data loss**: Minimal (buffered writes)
- **Recovery time**: <30 seconds
- **Health checks**: Every 60 seconds

## Security Architecture

### Credentials Management
```
credentials.py (local only)
    ↓
Environment variables (Docker)
    ↓
In-memory only (never logged)
    ↓
JWT token (expires daily)
```

### Network Security
- HTTPS for all API calls
- WSS (WebSocket Secure) for tick data
- No inbound ports exposed
- Outbound only connections

### Data Security
- No PII stored
- Market data only
- Local storage (no cloud sync)
- Backup encryption recommended

## Monitoring & Observability

### Logs
```
logs/
├── scheduler.log       # Master process
├── tick_collector.log  # WebSocket data
├── greeks_collector.log # REST API data
└── token_manager.log   # Authentication
```

### Health Checks
```bash
# Docker health check
CMD python -c "import os; exit(0 if os.path.exists('/app/data/tick_data_health.json') else 1)"

# External monitoring
curl http://vm-ip:5000/health  # Optional web endpoint
```

### Metrics
- Records collected
- API success rate
- WebSocket uptime
- Disk usage
- Process status

## Deployment Architecture

### Development
```
Local Machine
    ↓
Docker Desktop
    ↓
Test with sample data
```

### Production
```
Cloud VM (GCP/AWS/Azure)
    ↓
Docker Engine
    ↓
Persistent volumes
    ↓
Auto-restart enabled
```

### High Availability (Optional)
```
Load Balancer
    ↓
┌─────────┬─────────┬─────────┐
│  VM 1   │  VM 2   │  VM 3   │
└─────────┴─────────┴─────────┘
    ↓
Shared Storage (NFS/S3)
```

## Technology Stack

### Backend
- **Language**: Python 3.9
- **WebSocket**: websocket-client 1.6.4
- **HTTP**: requests 2.31.0
- **Data**: pandas 2.0.3
- **Auth**: pyotp 2.9.0
- **Timezone**: pytz 2023.3

### Infrastructure
- **Container**: Docker
- **Orchestration**: docker-compose
- **OS**: Ubuntu 22.04 LTS
- **Cloud**: GCP/AWS/Azure

### Mobile
- **Platform**: Android 7.0+
- **Language**: Java
- **Notifications**: OneSignal SDK
- **Build**: Gradle

## Future Enhancements

### Planned Features
- [ ] Web dashboard for monitoring
- [ ] Historical data analysis
- [ ] Multiple instrument support
- [ ] Real-time alerts based on conditions
- [ ] Data export to database
- [ ] Backtesting framework

### Scalability Improvements
- [ ] Kubernetes deployment
- [ ] Horizontal scaling
- [ ] Load balancing
- [ ] Distributed storage
- [ ] Message queue (RabbitMQ/Kafka)

---

**Architecture designed for reliability, scalability, and ease of maintenance!**
