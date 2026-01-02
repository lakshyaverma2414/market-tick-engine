#!/usr/bin/env python3
"""
Market Data Collection Scheduler
Orchestrates token refresh and data collection based on market hours
"""

import os
import sys
import time
import signal
import logging
import subprocess
from datetime import datetime, time as dt_time
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/app/logs/scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('scheduler')

# Market timing
MARKET_START = dt_time(9, 15, 0)
MARKET_END = dt_time(15, 30, 0)
TOKEN_REFRESH_TIME = dt_time(8, 30, 0)

# Process tracking
processes = {}
running = True

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    global running
    logger.info(f"Received signal {signum}, shutting down...")
    running = False
    stop_all_collectors()
    sys.exit(0)

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

def ist_now():
    """Get current IST time"""
    return datetime.now()

def is_weekday():
    """Check if today is a weekday (Monday=0 to Friday=4)"""
    return ist_now().weekday() < 5

def is_market_hours():
    """Check if current time is within market hours"""
    if not is_weekday():
        return False
    current_time = ist_now().time()
    return MARKET_START <= current_time <= MARKET_END

def wait_until(target_time):
    """Wait until specific time"""
    while running:
        now = ist_now()
        current_time = now.time()
        
        if current_time >= target_time:
            break
        
        # Calculate sleep time
        target_datetime = now.replace(hour=target_time.hour, minute=target_time.minute, second=target_time.second)
        if current_time > target_time:
            # Target is tomorrow
            from datetime import timedelta
            target_datetime += timedelta(days=1)
        
        sleep_seconds = (target_datetime - now).total_seconds()
        
        if sleep_seconds > 300:  # More than 5 minutes
            logger.info(f"Waiting {sleep_seconds/60:.1f} minutes until {target_time.strftime('%H:%M:%S')}")
            time.sleep(300)
        else:
            time.sleep(max(1, sleep_seconds))

def run_token_refresh():
    """Run token manager to refresh JWT token"""
    logger.info("🔑 Running token refresh...")
    try:
        result = subprocess.run(
            [sys.executable, '/app/src/token_manager.py'],
            capture_output=True,
            text=True,
            timeout=60
        )
        if result.returncode == 0:
            logger.info("✅ Token refresh successful")
            return True
        else:
            logger.error(f"❌ Token refresh failed: {result.stderr}")
            return False
    except Exception as e:
        logger.error(f"❌ Token refresh error: {e}")
        return False

def start_collector(name, script_path):
    """Start a data collector script"""
    if name in processes and processes[name].poll() is None:
        logger.warning(f"{name} already running")
        return
    
    logger.info(f"🚀 Starting {name}...")
    try:
        process = subprocess.Popen(
            [sys.executable, script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        processes[name] = process
        logger.info(f"✅ {name} started (PID: {process.pid})")
    except Exception as e:
        logger.error(f"❌ Failed to start {name}: {e}")

def stop_collector(name):
    """Stop a data collector script"""
    if name not in processes:
        return
    
    process = processes[name]
    if process.poll() is not None:
        logger.info(f"{name} already stopped")
        return
    
    logger.info(f"🛑 Stopping {name}...")
    try:
        process.terminate()
        process.wait(timeout=10)
        logger.info(f"✅ {name} stopped gracefully")
    except subprocess.TimeoutExpired:
        logger.warning(f"Force killing {name}...")
        process.kill()
        process.wait()
    except Exception as e:
        logger.error(f"Error stopping {name}: {e}")

def stop_all_collectors():
    """Stop all running collectors"""
    for name in list(processes.keys()):
        stop_collector(name)

def monitor_collectors():
    """Monitor collector processes and restart if crashed"""
    for name, process in list(processes.items()):
        if process.poll() is not None:
            logger.warning(f"⚠️ {name} stopped unexpectedly (exit code: {process.returncode})")
            if is_market_hours() and running:
                logger.info(f"Restarting {name}...")
                if 'tick' in name:
                    start_collector(name, '/app/src/tick_50_per_data.py')
                elif 'greeks' in name:
                    start_collector(name, '/app/src/greeks.py')

def main():
    """Main scheduler loop"""
    logger.info("=" * 60)
    logger.info("🚀 Market Data Collection Scheduler Started")
    logger.info("=" * 60)
    
    while running:
        try:
            now = ist_now()
            current_time = now.time()
            
            # Check if weekend
            if not is_weekday():
                logger.info(f"📅 Weekend - Sleeping until Monday")
                time.sleep(3600)  # Sleep 1 hour
                continue
            
            # Before token refresh time
            if current_time < TOKEN_REFRESH_TIME:
                logger.info(f"⏰ Waiting for token refresh time ({TOKEN_REFRESH_TIME.strftime('%H:%M:%S')})")
                wait_until(TOKEN_REFRESH_TIME)
                continue
            
            # Token refresh time (08:30 AM)
            if TOKEN_REFRESH_TIME <= current_time < MARKET_START:
                # Check if we already refreshed today
                jwt_path = Path('/app/config/jwt.json')
                needs_refresh = True
                
                if jwt_path.exists():
                    import json
                    try:
                        with open(jwt_path) as f:
                            jwt_data = json.load(f)
                        # Check if token was created today
                        # For simplicity, refresh once per day
                        needs_refresh = True
                    except:
                        needs_refresh = True
                
                if needs_refresh:
                    success = run_token_refresh()
                    if not success:
                        logger.error("Token refresh failed, waiting 5 minutes before retry...")
                        time.sleep(300)
                        continue
                
                logger.info(f"⏳ Waiting for market open ({MARKET_START.strftime('%H:%M:%S')})")
                wait_until(MARKET_START)
                continue
            
            # Market hours (09:15 AM - 03:30 PM)
            if is_market_hours():
                # Start collectors if not running
                if 'tick_collector' not in processes or processes['tick_collector'].poll() is not None:
                    start_collector('tick_collector', '/app/src/tick_50_per_data.py')
                
                if 'greeks_collector' not in processes or processes['greeks_collector'].poll() is not None:
                    start_collector('greeks_collector', '/app/src/greeks.py')
                
                # Monitor collectors
                monitor_collectors()
                
                # Sleep for a bit before next check
                time.sleep(30)
            
            # After market close
            elif current_time > MARKET_END:
                logger.info("🔴 Market closed - Stopping collectors")
                stop_all_collectors()
                
                logger.info("😴 Sleeping until tomorrow 08:30 AM")
                # Sleep until next day
                time.sleep(3600)  # Sleep 1 hour and check again
        
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
            break
        except Exception as e:
            logger.error(f"Scheduler error: {e}", exc_info=True)
            time.sleep(60)
    
    logger.info("🏁 Scheduler stopped")
    stop_all_collectors()

if __name__ == '__main__':
    main()
