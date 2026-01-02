import json
import logging
import http.client
import urllib.parse
import credentials

# Configure logging
logging.basicConfig(
    level=getattr(logging, credentials.LOG_LEVEL),
    format=credentials.LOG_FORMAT,
    handlers=[
        logging.FileHandler("notification_manager.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("notification_manager")

class NotificationManager:
    def __init__(self, app_id=None, api_key=None):
        """Initialize the notification manager with OneSignal credentials"""
        self.app_id = app_id or credentials.APP_ID
        self.api_key = api_key or credentials.API_KEY_ONE_SIGNAL
        self.onesignal_endpoint = "onesignal.com"
        self.last_error_sent = None  # To avoid sending duplicate errors
    
    def send_notification(self, title, message, data=None):
        """Send a notification to all subscribed devices"""
        try:
            logger.info(f"Sending notification: {title} - {message}")
            
            # Create the connection
            conn = http.client.HTTPSConnection(self.onesignal_endpoint)
            
            # Prepare the notification payload
            payload = {
                "app_id": self.app_id,
                "included_segments": ["All"],  # Send to all subscribed devices
                "headings": {"en": title},
                "contents": {"en": message},
                "data": data or {}
            }
            
            # Convert payload to JSON
            json_payload = json.dumps(payload)
            
            # Set headers
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Basic {self.api_key}"
            }
            
            # Send the request
            conn.request("POST", "/api/v1/notifications", json_payload, headers)
            
            # Get the response
            response = conn.getresponse()
            response_data = response.read().decode("utf-8")
            
            # Log the response
            if response.status == 200:
                logger.info(f"Notification sent successfully: {response_data}")
                return True
            else:
                logger.error(f"Failed to send notification: {response.status} - {response_data}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending notification: {str(e)}")
            return False
    
    def send_error_notification(self, error_message, error_source=None):
        """Send an error notification"""
        # Avoid sending duplicate errors in a short time period
        if error_message == self.last_error_sent:
            logger.info(f"Skipping duplicate error notification: {error_message}")
            return False
        
        self.last_error_sent = error_message
        
        title = f"Error in Token Manager"
        if error_source:
            title += f" - {error_source}"
            
        message = f"Error: {error_message}"
        
        data = {
            "error_source": error_source or "unknown",
            "timestamp": __import__('datetime').datetime.utcnow().isoformat()    
        }
        
        return self.send_notification(title, message, data)
    
    def send_token_refresh_notification(self, success=True):
        """Send a notification about token refresh status"""
        if success:
            title = "Token Refresh Successful"
            message = "Authentication token has been refreshed successfully."
        else:
            title = "Token Refresh Failed"
            message = "Failed to refresh authentication token. Check logs for details."
            
        return self.send_notification(title, message)

# For testing
if __name__ == "__main__":
    notification_manager = NotificationManager()
    notification_manager.send_notification(
        "Test Notification", 
        "This is a test notification from the Token Manager."
    ) 