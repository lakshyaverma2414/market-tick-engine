import json
import struct
import logging
import websocket
import time
import urllib.parse
import csv
import os
from datetime import datetime, time as dt_time
import sys
import threading
import uuid
import atexit
import random
import signal
import shutil
from datetime import timedelta

# Environment-aware paths
BASE_DIR = os.getenv('APP_DIR', '/app')
DATA_DIR = os.getenv('DATA_DIR', os.path.join(BASE_DIR, 'data'))
TICK_DATA_BASE = os.path.join(DATA_DIR, 'tick_data')
LOGS_DIR = os.getenv('LOGS_DIR', os.path.join(BASE_DIR, 'logs'))
CONFIG_DIR = os.getenv('CONFIG_DIR', os.path.join(BASE_DIR, 'config'))

# Create date-wise directory for today's data
def get_today_csv_dir():
    """Get today's date-wise CSV directory"""
    today = datetime.now().strftime('%Y%m%d')
    return os.path.join(TICK_DATA_BASE, today)

# Add config dir to path for imports
sys.path.insert(0, CONFIG_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, 'src'))

import credentials
from notification_manager import NotificationManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOGS_DIR, 'tick_collector.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create base directories
os.makedirs(TICK_DATA_BASE, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

HEALTH_CHECK_FILE = os.path.join(DATA_DIR, 'tick_data_health.json')

def is_market_hours():
    """Check if current time is within market hours"""
    now = datetime.now()
    if now.weekday() >= 5:
        return False
    market_start = dt_time(9, 15, 0)
    market_end = dt_time(15, 30, 0)
    current_time = now.time()
    return market_start <= current_time <= market_end

def graceful_shutdown(signum, frame):
    """Handle graceful shutdown"""
    logger.info("Shutdown signal received - closing files...")
    if 'smart_feed1' in globals():
        smart_feed1.close_all_files()
    if 'smart_feed2' in globals():
        smart_feed2.close_all_files()
    if 'smart_feed3' in globals():
        smart_feed3.close_all_files()
    sys.exit(0)

signal.signal(signal.SIGTERM, graceful_shutdown)
signal.signal(signal.SIGINT, graceful_shutdown)

class SmartAPIFeed:
    def __init__(self, base_feed_url, feed_token, auth_token, totp, subscription_token_list, include_bank_nifty_ltp=False):
        params = {
            "feedToken": feed_token,
            "authToken": auth_token,
            "totp": totp
        }
        query_string = urllib.parse.urlencode(params)
        self.feed_url = f"{base_feed_url}?{query_string}"
        self.input_request_dict = {}
        self.RESUBSCRIBE_FLAG = False
        self.wsapp = None
        self.subscription_token_list = subscription_token_list
        self.include_bank_nifty_ltp = include_bank_nifty_ltp
        
        self.file_handles = {}
        self.csv_writers = {}
        self.file_lock = threading.Lock()
        
        atexit.register(self.close_all_files)

        self.SUBSCRIBE_ACTION = 1
        self.LTP = 1
        self.QUOTE = 2
        self.SNAP_QUOTE = 3
        self.DEPTH = 4
        self.SUBSCRIPTION_MODE_MAP = {
            self.LTP: "LTP",
            self.QUOTE: "Quote",
            self.SNAP_QUOTE: "Snap Quote",
            self.DEPTH: "Depth"
        }
        self.LITTLE_ENDIAN_BYTE_ORDER = "<"
        
        self.fieldnames = [
            'timestamp', 'sequence_number', 'exchange_timestamp', 'last_traded_price', 'last_traded_quantity',
            'average_traded_price', 'volume_trade_for_the_day', 'total_buy_quantity', 'total_sell_quantity',
            'open_price_of_the_day', 'high_price_of_the_day', 'low_price_of_the_day', 'closed_price',
            'last_traded_timestamp', 'open_interest', 'open_interest_change_percentage', 'upper_circuit_limit',
            'lower_circuit_limit', '52_week_high_price', '52_week_low_price',
            'Bid_Price_1', 'Bid_Quantity_1', 'Bid_Flag_1', 'Bid_Orders_1',
            'Bid_Price_2', 'Bid_Quantity_2', 'Bid_Flag_2', 'Bid_Orders_2',
            'Bid_Price_3', 'Bid_Quantity_3', 'Bid_Flag_3', 'Bid_Orders_3',
            'Bid_Price_4', 'Bid_Quantity_4', 'Bid_Flag_4', 'Bid_Orders_4',
            'Bid_Price_5', 'Bid_Quantity_5', 'Bid_Flag_5', 'Bid_Orders_5',
            'Ask_Price_1', 'Ask_Quantity_1', 'Ask_Flag_1', 'Ask_Orders_1',
            'Ask_Price_2', 'Ask_Quantity_2', 'Ask_Flag_2', 'Ask_Orders_2',
            'Ask_Price_3', 'Ask_Quantity_3', 'Ask_Flag_3', 'Ask_Orders_3',
            'Ask_Price_4', 'Ask_Quantity_4', 'Ask_Flag_4', 'Ask_Orders_4',
            'Ask_Price_5', 'Ask_Quantity_5', 'Ask_Flag_5', 'Ask_Orders_5',
            'ltp_change'
        ]
        
        self.bank_nifty_fieldnames = ["timestamp", "exchange_timestamp", "last_traded_price"]
        self.last_data_received = datetime.now()
        self.current_date = datetime.now().strftime('%Y%m%d')
        self.csv_dir = get_today_csv_dir()
        os.makedirs(self.csv_dir, exist_ok=True)
        logger.info(f"Saving data to: {self.csv_dir}")
        self.update_health_check("Initializing")

    def get_csv_writer(self, token):
        """Get or create CSV writer for token"""
        # Check if date changed (new day started)
        current_date = datetime.now().strftime('%Y%m%d')
        if current_date != self.current_date:
            logger.info(f"Date changed from {self.current_date} to {current_date} - closing old files")
            self.close_all_files()
            self.current_date = current_date
            self.csv_dir = get_today_csv_dir()
            os.makedirs(self.csv_dir, exist_ok=True)
            logger.info(f"New data directory: {self.csv_dir}")
        
        if token in self.csv_writers:
            return self.csv_writers[token]
        
        with self.file_lock:
            if token in self.csv_writers:
                return self.csv_writers[token]
            
            csv_file = os.path.join(self.csv_dir, f"{token}.csv")
            file_exists = os.path.exists(csv_file) and os.path.getsize(csv_file) > 0
            
            self.file_handles[token] = open(csv_file, mode='a', newline='', buffering=1)
            
            writer = csv.DictWriter(self.file_handles[token], fieldnames=self.fieldnames)
            if not file_exists:
                writer.writeheader()
                self.file_handles[token].flush()
            
            self.csv_writers[token] = writer
            return writer

    def close_file(self, token):
        """Close file handle for token"""
        if token in self.file_handles:
            try:
                self.file_handles[token].close()
                del self.file_handles[token]
                if token in self.csv_writers:
                    del self.csv_writers[token]
            except Exception as e:
                logger.error(f"Error closing file for token {token}: {e}")

    def close_all_files(self):
        """Close all file handles"""
        for token in list(self.file_handles.keys()):
            self.close_file(token)
        self.update_health_check("Files closed")

    def save_bank_nifty_data(self, data):
        """Save Bank Nifty LTP data"""
        # Check if date changed
        current_date = datetime.now().strftime('%Y%m%d')
        if current_date != self.current_date:
            self.current_date = current_date
            self.csv_dir = get_today_csv_dir()
            os.makedirs(self.csv_dir, exist_ok=True)
        
        bank_nifty_csv = os.path.join(self.csv_dir, "ltp_of_bank_nifty.csv")
        file_exists = os.path.isfile(bank_nifty_csv)
        try:
            with open(bank_nifty_csv, mode='a', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=self.bank_nifty_fieldnames)
                if not file_exists:
                    writer.writeheader()
                row = {
                    "timestamp": datetime.now().isoformat(),
                    "exchange_timestamp": data.get("exchange_timestamp"),
                    "last_traded_price": data.get("last_traded_price")
                }
                writer.writerow(row)
                csvfile.flush()
        except Exception as e:
            logger.error(f"Error saving Bank Nifty data: {e}")

    def subscribe(self, correlation_id, mode, token_list):
        try:
            request_data = {
                "correlationID": correlation_id,
                "action": self.SUBSCRIBE_ACTION,
                "params": {
                    "mode": mode,
                    "tokenList": token_list
                }
            }
            if self.input_request_dict.get(mode) is None:
                self.input_request_dict[mode] = {}
            for token in token_list:
                if token['exchangeType'] in self.input_request_dict[mode]:
                    self.input_request_dict[mode][token['exchangeType']].extend(token["tokens"])
                else:
                    self.input_request_dict[mode][token['exchangeType']] = token["tokens"]

            if self.wsapp:
                self.wsapp.send(json.dumps(request_data))
                self.RESUBSCRIBE_FLAG = True
                self.update_health_check("Subscribed")
        except Exception as e:
            logger.error(f"Error during subscribe: {e}")

    def _unpack_data(self, binary_data, start, end, byte_format="I"):
        return struct.unpack(self.LITTLE_ENDIAN_BYTE_ORDER + byte_format, binary_data[start:end])

    @staticmethod
    def _parse_token_value(binary_packet):
        token = ""
        for b in binary_packet:
            if chr(b) == '\x00':
                return token
            token += chr(b)
        return token

    def _parse_best_5_buy_and_sell_data(self, binary_packets):
        def split_packets(binary_packets):
            packets = []
            i = 0
            while i < len(binary_packets):
                packets.append(binary_packets[i: i + 20])
                i += 20
            return packets

        packets = split_packets(binary_packets)
        best_5_buy_data = []
        best_5_sell_data = []
        for packet in packets:
            each_data = {
                "flag": self._unpack_data(packet, 0, 2, byte_format="H")[0],
                "quantity": self._unpack_data(packet, 2, 10, byte_format="q")[0],
                "price": self._unpack_data(packet, 10, 18, byte_format="q")[0],
                "no_of_orders": self._unpack_data(packet, 18, 20, byte_format="H")[0]
            }
            if each_data["flag"] == 0:
                best_5_buy_data.append(each_data)
            else:
                best_5_sell_data.append(each_data)
        return {
            "best_5_buy_data": best_5_buy_data,
            "best_5_sell_data": best_5_sell_data
        }

    def _parse_binary_data(self, binary_data):
        parsed_data = {
            "subscription_mode": self._unpack_data(binary_data, 0, 1, byte_format="B")[0],
            "exchange_type": self._unpack_data(binary_data, 1, 2, byte_format="B")[0],
            "token": self._parse_token_value(binary_data[2:27]),
            "sequence_number": self._unpack_data(binary_data, 27, 35, byte_format="q")[0],
            "exchange_timestamp": self._unpack_data(binary_data, 35, 43, byte_format="q")[0],
            "last_traded_price": self._unpack_data(binary_data, 43, 51, byte_format="q")[0]
        }
        try:
            parsed_data["subscription_mode_val"] = self.SUBSCRIPTION_MODE_MAP.get(parsed_data["subscription_mode"])
            if parsed_data["subscription_mode"] in [self.QUOTE, self.SNAP_QUOTE]:
                parsed_data["last_traded_quantity"] = self._unpack_data(binary_data, 51, 59, byte_format="q")[0]
                parsed_data["average_traded_price"] = self._unpack_data(binary_data, 59, 67, byte_format="q")[0]
                parsed_data["volume_trade_for_the_day"] = self._unpack_data(binary_data, 67, 75, byte_format="q")[0]
                parsed_data["total_buy_quantity"] = self._unpack_data(binary_data, 75, 83, byte_format="d")[0]
                parsed_data["total_sell_quantity"] = self._unpack_data(binary_data, 83, 91, byte_format="d")[0]
                parsed_data["open_price_of_the_day"] = self._unpack_data(binary_data, 91, 99, byte_format="q")[0]
                parsed_data["high_price_of_the_day"] = self._unpack_data(binary_data, 99, 107, byte_format="q")[0]
                parsed_data["low_price_of_the_day"] = self._unpack_data(binary_data, 107, 115, byte_format="q")[0]
                parsed_data["closed_price"] = self._unpack_data(binary_data, 115, 123, byte_format="q")[0]
            if parsed_data["subscription_mode"] == self.SNAP_QUOTE:
                parsed_data["last_traded_timestamp"] = self._unpack_data(binary_data, 123, 131, byte_format="q")[0]
                parsed_data["open_interest"] = self._unpack_data(binary_data, 131, 139, byte_format="q")[0]
                parsed_data["open_interest_change_percentage"] = self._unpack_data(binary_data, 139, 147, byte_format="q")[0]
                parsed_data["upper_circuit_limit"] = self._unpack_data(binary_data, 347, 355, byte_format="q")[0]
                parsed_data["lower_circuit_limit"] = self._unpack_data(binary_data, 355, 363, byte_format="q")[0]
                parsed_data["52_week_high_price"] = self._unpack_data(binary_data, 363, 371, byte_format="q")[0]
                parsed_data["52_week_low_price"] = self._unpack_data(binary_data, 371, 379, byte_format="q")[0]
                best_5 = self._parse_best_5_buy_and_sell_data(binary_data[147:347])
                parsed_data["best_5_buy_data"] = best_5["best_5_buy_data"]
                parsed_data["best_5_sell_data"] = best_5["best_5_sell_data"]
            return parsed_data
        except Exception as e:
            logger.error(f"Error parsing binary data: {e}")
            raise e

    def save_to_csv(self, data):
        token = None
        try:
            token = data.get('token', 'unknown')
            if token == "99926009":
                self.save_bank_nifty_data(data)
                return

            if token == 'unknown' or not token:
                return
            
            writer = self.get_csv_writer(token)
            
            best_5_buy = data.get("best_5_buy_data", [])
            best_5_sell = data.get("best_5_sell_data", [])
            bid_prices = [best_5_buy[i].get("price") if i < len(best_5_buy) else None for i in range(5)]
            bid_quantities = [best_5_buy[i].get("quantity") if i < len(best_5_buy) else None for i in range(5)]
            ask_prices = [best_5_sell[i].get("price") if i < len(best_5_sell) else None for i in range(5)]
            ask_quantities = [best_5_sell[i].get("quantity") if i < len(best_5_sell) else None for i in range(5)]
            
            ltp_change = None
            last_traded_price = data.get("last_traded_price")
            closed_price = data.get("closed_price")
            if last_traded_price is not None and closed_price is not None:
                ltp_change = last_traded_price - closed_price

            writer.writerow({
                'timestamp': datetime.now().isoformat(),
                'sequence_number': data.get("sequence_number"),
                'exchange_timestamp': data.get("exchange_timestamp"),
                'last_traded_price': last_traded_price,
                'last_traded_quantity': data.get("last_traded_quantity"),
                'average_traded_price': data.get("average_traded_price"),
                'volume_trade_for_the_day': data.get("volume_trade_for_the_day"),
                'total_buy_quantity': data.get("total_buy_quantity"),
                'total_sell_quantity': data.get("total_sell_quantity"),
                'open_price_of_the_day': data.get("open_price_of_the_day"),
                'high_price_of_the_day': data.get("high_price_of_the_day"),
                'low_price_of_the_day': data.get("low_price_of_the_day"),
                'closed_price': closed_price,
                'last_traded_timestamp': data.get("last_traded_timestamp"),
                'open_interest': data.get("open_interest"),
                'open_interest_change_percentage': data.get("open_interest_change_percentage"),
                'upper_circuit_limit': data.get("upper_circuit_limit"),
                'lower_circuit_limit': data.get("lower_circuit_limit"),
                '52_week_high_price': data.get("52_week_high_price"),
                '52_week_low_price': data.get("52_week_low_price"),
                'Bid_Price_1': bid_prices[0], 'Bid_Quantity_1': bid_quantities[0],
                'Bid_Price_2': bid_prices[1], 'Bid_Quantity_2': bid_quantities[1],
                'Bid_Price_3': bid_prices[2], 'Bid_Quantity_3': bid_quantities[2],
                'Bid_Price_4': bid_prices[3], 'Bid_Quantity_4': bid_quantities[3],
                'Bid_Price_5': bid_prices[4], 'Bid_Quantity_5': bid_quantities[4],
                'Ask_Price_1': ask_prices[0], 'Ask_Quantity_1': ask_quantities[0],
                'Ask_Price_2': ask_prices[1], 'Ask_Quantity_2': ask_quantities[1],
                'Ask_Price_3': ask_prices[2], 'Ask_Quantity_3': ask_quantities[2],
                'Ask_Price_4': ask_prices[3], 'Ask_Quantity_4': ask_quantities[3],
                'Ask_Price_5': ask_prices[4], 'Ask_Quantity_5': ask_quantities[4],
                'ltp_change': ltp_change
            })
            self.file_handles[token].flush()
            if random.random() < 0.01:
                self.close_file(token)
        except Exception as e:
            logger.error(f"Failed to save data for token {token}: {e}")
            try:
                if token:
                    self.close_file(token)
            except:
                pass

    def on_message(self, ws, message):
        try:
            self.last_data_received = datetime.now()
            if isinstance(message, bytes):
                parsed_data = self._parse_binary_data(message)
                self.save_to_csv(parsed_data)
            else:
                data = json.loads(message)
                self.save_to_csv(data)
            if random.random() < 0.001:
                self.update_health_check()
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    def on_error(self, ws, error):
        logger.error(f"WebSocket error: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        logger.info(f"WebSocket closed: {close_status_code} - {close_msg}")
        self.close_all_files()

    def subscribe_multiple(self):
        """Subscribe to multiple modes"""
        try:
            correlation_id_tick = str(uuid.uuid4()).replace('-', '')[:10]
            tick_mode = self.SNAP_QUOTE
            tick_token_list = [{"exchangeType": 2, "tokens": self.subscription_token_list}]
            self.subscribe(correlation_id_tick, tick_mode, tick_token_list)
        except Exception as e:
            logger.error(f"Failed to subscribe to Snap Quote: {e}")

        if self.include_bank_nifty_ltp:
            try:
                correlation_id_ltp = str(uuid.uuid4()).replace('-', '')[:10]
                ltp_mode = self.LTP
                bank_nifty_token = [{"exchangeType": 1, "tokens": ["99926009"]}]
                self.subscribe(correlation_id_ltp, ltp_mode, bank_nifty_token)
            except Exception as e:
                logger.error(f"Failed to subscribe to Bank Nifty LTP: {e}")

        try:
            correlation_id_extra = str(uuid.uuid4()).replace('-', '')[:10]
            ltp_mode = self.LTP
            extra_token_list = [{"exchangeType": 1, "tokens": ['1333', '3045', '4963']}]
            self.subscribe(correlation_id_extra, ltp_mode, extra_token_list)
        except Exception as e:
            logger.error(f"Failed to subscribe to extra LTP: {e}")

    def on_open(self, ws):
        logger.info("WebSocket connection opened")
        self.update_health_check("Connection opened")
        self.subscribe_multiple()

    def run(self):
        logger.info(f"Starting WebSocket with {len(self.subscription_token_list)} tokens")
        self.update_health_check("Starting connection")
        retry_count = 0
        max_retries = 10
        retry_delay = 5
        
        while True:
            try:
                self.wsapp = websocket.WebSocketApp(
                    self.feed_url,
                    on_open=self.on_open,
                    on_message=self.on_message,
                    on_error=self.on_error,
                    on_close=self.on_close
                )
                self.wsapp.run_forever(ping_interval=30, ping_timeout=10)
                logger.warning("WebSocket closed, reconnecting...")
                retry_count += 1
                if retry_count > max_retries:
                    retry_count = 0
                    retry_delay = min(retry_delay * 2, 300)
                self.close_all_files()
                time.sleep(retry_delay)
            except Exception as e:
                logger.error(f"Fatal error: {e}")
                self.close_all_files()
                time.sleep(retry_delay)

    def update_health_check(self, status="Running"):
        try:
            health_data = {
                "last_update": datetime.now().isoformat(),
                "last_data_received": self.last_data_received.isoformat(),
                "status": status,
                "active_connection": self.wsapp is not None,
                "token_count": len(self.subscription_token_list),
                "open_files": len(self.file_handles),
                "service": "tick_50_per_data"
            }
            with open(HEALTH_CHECK_FILE, 'w') as f:
                json.dump(health_data, f)
        except Exception as e:
            logger.error(f"Failed to update health check: {e}")

if __name__ == '__main__':
    notification_manager = NotificationManager()
    BASE_FEED_URL = "wss://smartapisocket.angelone.in/smart-stream"

    while True:
        if not is_market_hours():
            current_time = datetime.now()
            if current_time.weekday() >= 5:
                logger.info("Weekend - sleeping...")
                time.sleep(3600)
            else:
                logger.info("Outside market hours - sleeping...")
                time.sleep(300)
            continue

        jwt_token = credentials.load_jwt_token()
        feed_token = credentials.load_feed_token()
        if not jwt_token or not feed_token:
            logger.error("Failed to get tokens")
            notification_manager.send_error_notification("Failed to get tokens", "tick_50_per_data")
            sys.exit(1)
        
        notification_manager.send_notification(
            "Tick Data Collection Started",
            f"Started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        
        FEED_TOKEN = feed_token
        AUTH_TOKEN = jwt_token
        TOTP = f"{credentials.vaild_totp}"

        token_list1 = credentials.token_list1
        token_list2 = credentials.token_list2
        token_list3 = credentials.token_list3
        
        smart_feed1 = SmartAPIFeed(BASE_FEED_URL, FEED_TOKEN, AUTH_TOKEN, TOTP, subscription_token_list=token_list1, include_bank_nifty_ltp=True)
        smart_feed2 = SmartAPIFeed(BASE_FEED_URL, FEED_TOKEN, AUTH_TOKEN, TOTP, subscription_token_list=token_list2)
        smart_feed3 = SmartAPIFeed(BASE_FEED_URL, FEED_TOKEN, AUTH_TOKEN, TOTP, subscription_token_list=token_list3)
        
        threads = []
        for idx, feed in enumerate([smart_feed1, smart_feed2, smart_feed3], start=1):
            t = threading.Thread(target=feed.run, name=f"FeedThread{idx}")
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
