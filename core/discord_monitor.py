"""Enhanced Discord monitoring system with improved reliability and stock tracking"""
import requests
import json
import re
import time
import threading
from typing import Optional, Callable, Dict, Any
from datetime import datetime
from config.discord_config import DiscordConfig
from utils.logger import Logger

class DiscordMonitor:
    """Enhanced Discord monitoring with auto-reconnect and robust parsing"""
    
    def __init__(self, on_stock_update: Optional[Callable[[int, str], None]] = None):
        self.config = DiscordConfig()
        self.logger = Logger("DiscordMonitor")
        self.on_stock_update = on_stock_update
        
        # State
        self.current_stock = 0
        self.last_message = ""
        self.last_message_id = ""
        self.is_monitoring = False
        self.monitor_thread = None
        
        # Connection state
        self.connection_errors = 0
        self.max_connection_errors = 10
        self.retry_delay = 5.0
        
        # Stock patterns for parsing
        self.stock_patterns = [
            r'(\d+)\s*ROBUX',
            r'(\d+)\s*robux',
            r'Stock:\s*(\d+)',
            r'Available:\s*(\d+)',
            r'Balance:\s*(\d+)',
        ]
    
    def start_monitoring(self):
        """Start Discord monitoring in background thread"""
        if self.is_monitoring:
            self.logger.warning("Discord monitoring already running")
            return
        
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        self.logger.success("Discord monitoring started")
    
    def stop_monitoring(self):
        """Stop Discord monitoring"""
        self.is_monitoring = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=2.0)
        self.logger.info("Discord monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        self.logger.info("Discord monitoring loop started")
        consecutive_failures = 0
        
        while self.is_monitoring:
            try:
                success = self._check_for_updates()
                
                if success:
                    consecutive_failures = 0
                    self.connection_errors = 0
                else:
                    consecutive_failures += 1
                    
                    # Increase delay on consecutive failures
                    if consecutive_failures > 3:
                        time.sleep(min(self.retry_delay * consecutive_failures, 30))
                        continue
                
                # Normal monitoring interval
                time.sleep(1.0)
                
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {str(e)}")
                consecutive_failures += 1
                time.sleep(self.retry_delay)
        
        self.logger.info("Discord monitoring loop stopped")
    
    def _check_for_updates(self) -> bool:
        """Check Discord for new messages and stock updates"""
        try:
            # Get latest message
            response = requests.get(
                self.config.get_channel_url(),
                headers=self.config.get_headers(),
                timeout=10
            )
            
            if response.status_code == 429:
                # Rate limited
                retry_after = response.headers.get('Retry-After', '60')
                self.logger.warning(f"Rate limited, waiting {retry_after} seconds")
                time.sleep(int(retry_after))
                return False
            
            if response.status_code != 200:
                self.connection_errors += 1
                self.logger.error(f"Discord API returned status {response.status_code}")
                
                if self.connection_errors >= self.max_connection_errors:
                    self.logger.critical("Too many connection errors, stopping monitoring")
                    self.is_monitoring = False
                
                return False
            
            # Parse response
            data = response.json()
            if not data:
                return True  # No messages, but connection is OK
            
            message = data[0]
            message_id = message.get('id', '')
            message_content = message.get('content', '')
            
            # Check if this is a new message
            if message_id != self.last_message_id:
                self.last_message_id = message_id
                self.last_message = message_content
                
                self.logger.info(f"New Discord message: {message_content[:100]}...")
                
                # Parse stock from message
                new_stock = self._parse_stock_from_message(message_content)
                
                if new_stock is not None and new_stock != self.current_stock:
                    old_stock = self.current_stock
                    self.current_stock = new_stock
                    
                    self.logger.success(f"Stock updated: {old_stock} → {new_stock}")
                    
                    # Notify listeners
                    if self.on_stock_update:
                        try:
                            self.on_stock_update(new_stock, message_content)
                        except Exception as e:
                            self.logger.error(f"Error in stock update callback: {str(e)}")
            
            return True
            
        except requests.exceptions.Timeout:
            self.logger.warning("Discord API timeout")
            return False
        except requests.exceptions.ConnectionError:
            self.connection_errors += 1
            self.logger.error(f"Discord connection error (count: {self.connection_errors})")
            return False
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse Discord response: {str(e)}")
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error checking Discord: {str(e)}")
            return False
    
    def _parse_stock_from_message(self, message: str) -> Optional[int]:
        """Parse stock amount from Discord message using multiple patterns"""
        if not message:
            return None
        
        # Try each pattern
        for pattern in self.stock_patterns:
            matches = re.finditer(pattern, message, re.IGNORECASE)
            for match in matches:
                try:
                    stock_value = int(match.group(1))
                    if 0 <= stock_value <= 10000000:  # Reasonable range
                        self.logger.debug(f"Parsed stock {stock_value} using pattern: {pattern}")
                        return stock_value
                except (ValueError, IndexError):
                    continue
        
        # Try to find any number that might be stock
        numbers = re.findall(r'\b(\d+)\b', message)
        if numbers:
            # Look for context clues
            message_lower = message.lower()
            for num_str in numbers:
                try:
                    num = int(num_str)
                    if 10 <= num <= 10000000:  # Reasonable stock range
                        # Check if it's mentioned near stock-related keywords
                        num_pos = message_lower.find(num_str)
                        context = message_lower[max(0, num_pos-20):num_pos+20]
                        
                        stock_keywords = ['stock', 'robux', 'available', 'balance', 'funds']
                        if any(keyword in context for keyword in stock_keywords):
                            self.logger.debug(f"Found stock {num} from context analysis")
                            return num
                except ValueError:
                    continue
        
        self.logger.debug(f"No stock found in message: {message[:50]}...")
        return None
    
    def get_current_stock(self) -> int:
        """Get current stock value"""
        return self.current_stock
    
    def get_last_message(self) -> str:
        """Get last Discord message"""
        return self.last_message
    
    def is_connected(self) -> bool:
        """Check if monitoring is active and connected"""
        return self.is_monitoring and self.connection_errors < self.max_connection_errors
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get detailed connection status"""
        return {
            'is_monitoring': self.is_monitoring,
            'is_connected': self.is_connected(),
            'connection_errors': self.connection_errors,
            'current_stock': self.current_stock,
            'last_message_preview': self.last_message[:50] + "..." if len(self.last_message) > 50 else self.last_message,
            'last_update': datetime.now().strftime('%H:%M:%S')
        }
    
    def force_refresh(self):
        """Force immediate check for updates"""
        if not self.is_monitoring:
            self.logger.warning("Cannot force refresh - monitoring not active")
            return
        
        self.logger.info("Forcing Discord refresh...")
        self._check_for_updates()
    
    def update_config(self, token: str = None, channel_id: str = None):
        """Update Discord configuration"""
        if token:
            self.config.set_token(token)
            self.logger.info("Discord token updated")
        
        if channel_id:
            self.config.set_channel_id(channel_id)
            self.logger.info(f"Discord channel updated to: {channel_id}")