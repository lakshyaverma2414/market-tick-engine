#!/usr/bin/env python3
"""Production-ready Option Greeks Collector"""

import os
import sys
import json
import time
import signal
import requests
from requests.adapters import HTTPAdapter
import pandas as pd
import logging
from datetime import datetime, timedelta, time as dt_time
from pathlib import Path

# Environment-aware paths
BASE_DIR = os.getenv('APP_DIR', '/app')
DATA_DIR = os.getenv('DATA_DIR', os.path.join(BASE_DIR, 'data'))
GREEKS_DATA_DIR = os.path.join(DATA_DIR, 'greeks_data')
LOGS_DIR = os.getenv('LOGS_DIR', os.path.join(BASE_DIR, 'logs'))
CONFIG_DIR = os.getenv('CONFIG_DIR', os.path.join(BASE_DIR, 'src'))

# Add to path
sys.path.insert(0, CONFIG_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, 'src'))

import credentials

# Create directories
os.makedirs(GREEKS_DATA_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOGS_DIR, 'greeks_collector.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Constants
GREEKS_RATE_LIMIT = 1
JWT_PATH = os.path.join(CONFIG_DIR, 'jwt.json')
REQUEST_TIMEOUT = 20
API_ENDPOINT = "https://apiconnect.angelone.in/rest/secure/angelbroking/marketData/v1/optionGreek"
CURRENT_EXPIRIES = credentials.CURRENT_EXPIRIES

MARKET_START_HOUR = 9
MARKET_START_MINUTE = 15
MARKET_END_HOUR = 15
MARKET_END_MINUTE = 30

def ist_now():
    return datetime.now()

def send_notification(title, message):
    """Send notification"""
    try:
        url = "https://onesignal.com/api/v1/notifications"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Basic {credentials.API_KEY_ONE_SIGNAL}"
        }
        payload = {
            "app_id": credentials.APP_ID,
            "included_segments": ["All"],
            "headings": {"en": title},
            "contents": {"en": message}
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=5)
        return resp.status_code == 200
    except:
        return False

class CircuitBreaker:
    def __init__(self, failure_threshold=5, recovery_timeout=60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'CLOSED'

    def call(self, func, *args, **kwargs):
        if self.state == 'OPEN':
            if (self.last_failure_time is not None and
                time.time() - self.last_failure_time > self.recovery_timeout):
                self.state = 'HALF_OPEN'
            else:
                raise RuntimeError("Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e

    def on_success(self):
        self.failure_count = 0
        self.state = 'CLOSED'

    def on_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = 'OPEN'

def retry_on_failure(max_retries=3, delay=1.0):
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            self_obj = args[0] if args and hasattr(args[0], 'logger') else None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        wait_time = delay * (2 ** attempt)
                        if self_obj:
                            self_obj.logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {wait_time}s...")
                        time.sleep(wait_time)

            if last_exception:
                raise last_exception
        return wrapper
    return decorator

class OptionsGreeksCollector:
    def __init__(self, underlying_symbol="BANKNIFTY"):
        self.underlying_symbol = underlying_symbol.upper()
        self.base_dir = Path(GREEKS_DATA_DIR) / f"greeks_data_{underlying_symbol.lower()}"
        self.logs_dir = Path(LOGS_DIR) / "greeks"
        self.expiries = CURRENT_EXPIRIES
        self.last_request_time = 0
        self.logger = logger
        self.ensure_directories()

        self.running = False
        self.last_notify_time = ist_now() - timedelta(hours=1)
        self.consecutive_failures = 0
        self.max_consecutive_failures = 5
        self.session = self.create_session()
        self.total_records_saved = 0
        self.circuit_breaker = CircuitBreaker()

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self.logger.info(f"OptionsGreeksCollector initialized for {self.underlying_symbol}")

    def _signal_handler(self, signum, frame):
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False

    def create_session(self):
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'OptionsGreeksCollector/2.0',
            'Accept': 'application/json'
        })
        adapter = HTTPAdapter(pool_connections=5, pool_maxsize=10, max_retries=2)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
        return session

    def ensure_directories(self):
        for d in [self.base_dir, self.logs_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def is_market_open(self):
        now = ist_now()
        if now.weekday() >= 5:
            return False
        current_time = now.time()
        market_start = dt_time(hour=MARKET_START_HOUR, minute=MARKET_START_MINUTE)
        market_end = dt_time(hour=MARKET_END_HOUR, minute=MARKET_END_MINUTE)
        return market_start <= current_time <= market_end

    def load_jwt_token(self):
        try:
            jwt_path = Path(JWT_PATH)
            if not jwt_path.exists():
                self.logger.error(f"JWT file not found: {jwt_path}")
                return None

            with open(jwt_path, 'r') as f:
                token_data = json.load(f)

            jwt_token = token_data.get('data', {}).get('jwtToken', '')
            if not jwt_token:
                self.logger.error("JWT token missing")
                return None

            return jwt_token
        except Exception as e:
            self.logger.error(f"Failed to load JWT token: {e}")
            return None

    @retry_on_failure(max_retries=3, delay=1.0)
    def fetch_option_greeks(self, expiry_date):
        time_since_last = time.time() - self.last_request_time
        if time_since_last < GREEKS_RATE_LIMIT:
            time.sleep(GREEKS_RATE_LIMIT - time_since_last)

        jwt_token = self.load_jwt_token()
        if not jwt_token:
            return None

        headers = {
            'Authorization': f'Bearer {jwt_token}',
            'X-PrivateKey': credentials.api_key,
            'X-ClientLocalIP': credentials.local_ip,
            'X-ClientPublicIP': credentials.public_ip,
            'X-MACAddress': credentials.mac_address,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-UserType': 'USER',
            'X-SourceID': 'WEB'
        }

        payload = {
            "name": self.underlying_symbol,
            "expirydate": expiry_date
        }

        try:
            self.logger.info(f"Fetching Greeks: {self.underlying_symbol} {expiry_date}")
            response = self.session.post(API_ENDPOINT, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
            self.last_request_time = time.time()

            if response.status_code == 200:
                data = response.json()
                if not data.get('status'):
                    self.logger.error(f"API error: {data.get('message')}")
                    return None

                greeks_data = data.get('data', [])
                if len(greeks_data) == 0:
                    self.logger.warning(f"No Greeks data for {expiry_date}")
                    return None

                self.logger.info(f"Fetched {len(greeks_data)} records for {expiry_date}")
                self.consecutive_failures = 0
                return data
            else:
                self.logger.error(f"HTTP {response.status_code}")
                return None
        except Exception as e:
            self.logger.error(f"Request exception: {e}")
            return None

    def save_greeks_by_strike(self, greeks_data, expiry_date):
        if not greeks_data or not greeks_data.get('data'):
            return False

        try:
            today_date = ist_now().strftime('%Y%m%d')
            folder_name = f"{today_date}_options_greeks_{expiry_date}"
            expiry_folder = self.base_dir / folder_name
            calls_folder = expiry_folder / "calls"
            puts_folder = expiry_folder / "puts"

            for folder in [expiry_folder, calls_folder, puts_folder]:
                folder.mkdir(parents=True, exist_ok=True)

            timestamp = ist_now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
            records_saved = 0

            for option_data in greeks_data['data']:
                try:
                    if not isinstance(option_data, dict):
                        continue

                    strike_raw = option_data.get('strikePrice', '')
                    if not strike_raw:
                        continue

                    strike_price = str(strike_raw).replace('.000000', '').replace('.0', '')
                    option_type = option_data.get('optionType', '')
                    
                    if option_type not in ['CE', 'PE']:
                        continue

                    file_dir = calls_folder if option_type == 'CE' else puts_folder
                    filepath = file_dir / f"{strike_price}_{option_type}.csv"

                    row = {
                        'timestamp': timestamp,
                        'name': str(option_data.get('name', '')),
                        'expiry': str(option_data.get('expiry', '')),
                        'strikePrice': strike_price,
                        'optionType': option_type,
                        'delta': str(option_data.get('delta', '')),
                        'gamma': str(option_data.get('gamma', '')),
                        'theta': str(option_data.get('theta', '')),
                        'vega': str(option_data.get('vega', '')),
                        'impliedVolatility': str(option_data.get('impliedVolatility', '')),
                        'tradeVolume': str(option_data.get('tradeVolume', '')),
                        'collection_date': today_date
                    }

                    df = pd.DataFrame([row])
                    if filepath.exists():
                        df.to_csv(filepath, mode='a', header=False, index=False)
                    else:
                        df.to_csv(filepath, mode='w', header=True, index=False)

                    records_saved += 1
                except Exception as e:
                    self.logger.error(f"Error saving record: {e}")
                    continue

            self.logger.info(f"Saved {records_saved} records for {expiry_date}")
            self.total_records_saved += records_saved
            return records_saved > 0
        except Exception as e:
            self.logger.error(f"Critical error in save_greeks_by_strike: {e}")
            return False

    def handle_failures(self):
        self.consecutive_failures += 1
        if self.consecutive_failures >= self.max_consecutive_failures:
            self.logger.critical(f"{self.consecutive_failures} consecutive failures. Stopping.")
            send_notification("Greeks Collector STOPPED", "Too many failures")
            return True
        return False

    def run(self):
        self.logger.info(f"Starting Option Greeks Collector for {self.underlying_symbol}")
        send_notification("Greeks Collector Started", f"Collection started for {self.underlying_symbol}")

        cycle_count = 0
        self.running = True

        try:
            while self.running:
                cycle_count += 1
                now = ist_now()

                if now - self.last_notify_time >= timedelta(hours=2):
                    status_msg = f"Cycle {cycle_count}, Records: {self.total_records_saved}"
                    send_notification("System Status", status_msg)
                    self.last_notify_time = now

                if self.is_market_open():
                    cycle_success = False

                    for i, expiry in enumerate(self.expiries, 1):
                        if not self.running:
                            break

                        try:
                            data = self.circuit_breaker.call(self.fetch_option_greeks, expiry)
                            if data:
                                success = self.save_greeks_by_strike(data, expiry)
                                if success:
                                    cycle_success = True
                            if i < len(self.expiries) and self.running:
                                time.sleep(1)
                        except Exception as e:
                            self.logger.error(f"Error processing {expiry}: {e}")

                    if not cycle_success:
                        if self.handle_failures():
                            break
                    else:
                        self.consecutive_failures = 0

                else:
                    if cycle_count % 60 == 0:
                        self.logger.info("Market CLOSED - waiting...")

                if not self.running:
                    break

                time.sleep(GREEKS_RATE_LIMIT)

        except KeyboardInterrupt:
            self.logger.info("Interrupt received")
        except Exception as e:
            self.logger.critical(f"CRITICAL ERROR: {e}")
            send_notification("Greeks Collector CRITICAL ERROR", str(e))
        finally:
            self.cleanup()

    def cleanup(self):
        self.logger.info(f"Cleaning up... Total records: {self.total_records_saved}")
        try:
            self.session.close()
        except:
            pass
        send_notification("Greeks Collector Stopped", f"Total records: {self.total_records_saved}")

def main():
    try:
        if not Path(JWT_PATH).exists():
            raise FileNotFoundError(f"JWT file not found: {JWT_PATH}")

        collector = OptionsGreeksCollector("BANKNIFTY")
        collector.run()
    except Exception as e:
        logger.error(f"Failed to start collector: {e}")
        send_notification("Greeks Collector Startup Failed", str(e))
        sys.exit(1)

if __name__ == "__main__":
    main()
