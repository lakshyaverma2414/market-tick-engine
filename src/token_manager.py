import os
import sys
import json
import http.client
import pyotp
import logging
import time
from datetime import datetime

# Environment-aware paths
BASE_DIR = os.getenv('APP_DIR', '/app')
CONFIG_DIR = os.getenv('CONFIG_DIR', os.path.join(BASE_DIR, 'config'))
LOGS_DIR = os.getenv('LOGS_DIR', os.path.join(BASE_DIR, 'logs'))

# Add to path
sys.path.insert(0, CONFIG_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, 'src'))

import credentials
from save_file import save_to_file
import logout
from notification_manager import NotificationManager

# Create directories
os.makedirs(LOGS_DIR, exist_ok=True)
os.makedirs(CONFIG_DIR, exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(LOGS_DIR, "token_manager.log")),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("token_manager")

# Initialize notification manager
notification_manager = NotificationManager(credentials.APP_ID, credentials.API_KEY_ONE_SIGNAL)

class TokenManager:
    def __init__(self, jwt_file_path=None):
        if jwt_file_path is None:
            self.jwt_file_path = os.path.join(CONFIG_DIR, "jwt.json")
        else:
            self.jwt_file_path = os.path.abspath(jwt_file_path)
        self.token_data = None
        self.load_token_data()
    
    def load_token_data(self):
        """Load token data from JWT file"""
        try:
            if os.path.exists(self.jwt_file_path):
                with open(self.jwt_file_path, 'r') as file:
                    self.token_data = json.load(file)
                logger.info("Token data loaded successfully")
                return True
            else:
                logger.warning("JWT file does not exist. Will generate new token.")
                return False
        except Exception as e:
            logger.error(f"Error loading token data: {e}")
            notification_manager.send_error_notification(str(e), "TokenManager.load_token_data")
            return False
    
    def is_token_valid(self):
        """Check if token is valid"""
        if not self.token_data:
            return False
        
        try:
            jwt_token = self.token_data.get('data', {}).get('jwtToken', '')
            if not jwt_token:
                return False
            
            parts = jwt_token.split('.')
            if len(parts) != 3:
                return False
            
            import base64
            payload = parts[1]
            payload += '=' * (4 - len(payload) % 4) if len(payload) % 4 != 0 else ''
            
            try:
                decoded_payload = base64.b64decode(payload).decode('utf-8')
                payload_data = json.loads(decoded_payload)
                
                exp_time = payload_data.get('exp', 0)
                current_time = int(time.time())
                buffer_time = 3600
                
                if current_time + buffer_time >= exp_time:
                    logger.info("Token expired or will expire soon")
                    return False
                
                logger.info("Token is valid")
                return True
            except Exception as e:
                logger.error(f"Error decoding JWT: {e}")
                return False
                
        except Exception as e:
            logger.error(f"Error checking token validity: {e}")
            return False
    
    def logout(self):
        """Logout current session"""
        if not self.token_data:
            logger.warning("No token data to logout")
            return False
        
        data = self.token_data.get('data', {})
        jwt_token = data.get('jwtToken', '')
        clientcode = credentials.client_code
        
        status, response = logout.logout_flow(clientcode, jwt_token, credentials)
        if status == 200:
            logger.info("Logout successful")
            return True
        else:
            logger.error(f"Logout failed: {response}")
            return False

    def refresh_token(self):
        """Refresh authentication token"""
        try:
            logger.info("Logging out before refresh...")
            self.logout()
            logger.info("Refreshing authentication token...")
            
            if not credentials.totp:
                error_msg = "TOTP secret missing"
                logger.error(error_msg)
                notification_manager.send_error_notification(error_msg, "TokenManager.refresh_token")
                return False
            
            totp = pyotp.TOTP(credentials.totp).now()
            
            conn = http.client.HTTPSConnection("apiconnect.angelone.in")
            
            payload = json.dumps({
                "clientcode": credentials.client_code,
                "password": credentials.pin,
                "totp": totp
            })
            
            conn.request("POST", "/rest/auth/angelbroking/user/v1/loginByPassword", payload, credentials.headers)
            
            res = conn.getresponse()
            data = res.read()
            
            jwt_base = os.path.splitext(os.path.basename(self.jwt_file_path))[0]
            save_to_file(data, jwt_base, self.jwt_file_path)
            
            self.load_token_data()
            
            logger.info("Token refreshed successfully")
            notification_manager.send_token_refresh_notification(success=True)
            return True
        except Exception as e:
            error_msg = f"Error refreshing token: {e}"
            logger.error(error_msg)
            notification_manager.send_error_notification(error_msg, "TokenManager.refresh_token")
            notification_manager.send_token_refresh_notification(success=False)
            return False
    
    def get_tokens(self):
        """Get JWT, refresh, and feed tokens"""
        if not self.token_data or not self.is_token_valid():
            success = self.refresh_token()
            if not success:
                logger.error("Failed to refresh token")
                notification_manager.send_error_notification("Failed to refresh token", "TokenManager.get_tokens")
                return None, None, None
        
        data = self.token_data.get('data', {}) if self.token_data else {}
        jwt_token = data.get('jwtToken', '')
        refresh_token = data.get('refreshToken', '')
        feed_token = data.get('feedToken', '')
        
        return jwt_token, refresh_token, feed_token
     
    def ensure_valid_token(self):
        """Ensure valid token, refresh if necessary"""
        if not self.is_token_valid():
            return self.refresh_token()
        return True

if __name__ == "__main__":
    logger.info("Starting token refresh...")
    token_manager = TokenManager()
    jwt_token, refresh_token, feed_token = token_manager.get_tokens()
    if jwt_token and refresh_token and feed_token:
        logger.info("✅ Token refresh successful")
        print(f"JWT Token: {jwt_token[:30]}...")
        print(f"Refresh Token: {refresh_token[:30]}...")
        print(f"Feed Token: {feed_token[:30]}...")
    else:
        logger.error("❌ Failed to retrieve tokens")
        sys.exit(1)
