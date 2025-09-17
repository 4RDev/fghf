#!/usr/bin/env python3
"""
SirHurt Enhanced Pro Auto-Buyer - Complete Rewrite
Advanced Discord Monitoring & Auto-Purchase System with Enhanced Features

Features:
- Advanced AUTH_TOKEN management with auto-refresh and QR login
- Enhanced eligibility logic with proper robux calculation
- Modern scrollable GUI with no bugs
- Real-time Discord monitoring (1s intervals)
- Human-like form typing simulation
- Advanced response parsing with numerical extraction
- Comprehensive logging with color coding and filtering
- State persistence with atomic saves and recovery
- Desktop notifications and status indicators

Author: Enhanced by E1 Agent
Version: 3.0 Enhanced Pro
"""

import sys
import os
import json
import time
import threading
import queue
import re
import math
import random
import uuid
import sqlite3
import requests
import psutil
import atexit
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import concurrent.futures
from pathlib import Path

# GUI imports
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
import tkinter.scrolledtext as scrolledtext

# Browser automation
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

# QR Code for Discord login
try:
    import qrcode
    from PIL import Image, ImageTk
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

# Desktop notifications
try:
    import plyer
    NOTIFICATIONS_AVAILABLE = True
except ImportError:
    NOTIFICATIONS_AVAILABLE = False

# ==============================================
# DATA MODELS AND ENUMS
# ==============================================

class OrderStatus(Enum):
    WAITING = "waiting"
    ELIGIBLE = "eligible"
    PROCESSING = "processing" 
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"
    PAUSED = "paused"

class ItemStatus(Enum):
    WAITING = "waiting"
    ELIGIBLE = "eligible"
    PROCESSING = "processing"
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"

class LogLevel(Enum):
    SUCCESS = "SUCCESS"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    DEBUG = "DEBUG"

@dataclass
class OrderItem:
    """Enhanced order item with eligibility calculation"""
    link: str
    amount: int
    resend_count: int = 1
    sent_amount: int = 0
    status: ItemStatus = ItemStatus.WAITING
    retry_count: int = 0
    last_error: str = ""
    required_robux: int = 0  # Calculated using formula
    
    def __post_init__(self):
        """Calculate required robux using eligibility formula"""
        self.calculate_required_robux()
    
    def calculate_required_robux(self):
        """Calculate required robux using formula: ceil(amount ÷ 0.7) × resend_count"""
        self.required_robux = math.ceil(self.amount / 0.7) * self.resend_count

@dataclass
class Order:
    """Enhanced order with eligibility tracking"""
    id: str
    username: str
    session_key: str
    robux_key: str
    items: List[OrderItem]
    status: OrderStatus = OrderStatus.WAITING
    priority: int = 1
    created_at: datetime = None
    total_sent: int = 0
    retry_count: int = 0
    total_required_robux: int = 0  # Sum of all items' required robux
    
    def __post_init__(self):
        """Calculate total required robux"""
        if self.created_at is None:
            self.created_at = datetime.now()
        self.calculate_total_required_robux()
    
    def calculate_total_required_robux(self):
        """Calculate total required robux for all items"""
        self.total_required_robux = sum(item.required_robux for item in self.items)
    
    def get_minimum_required_robux(self) -> int:
        """Get minimum robux required for at least one item to be eligible"""
        if not self.items:
            return 0
        return min(item.required_robux for item in self.items)
    
    def check_eligibility(self, current_stock: int) -> bool:
        """Check if order is eligible based on current stock"""
        min_required = self.get_minimum_required_robux()
        return current_stock >= min_required

# ==============================================
# DISCORD TOKEN MANAGER WITH AUTO-REFRESH
# ==============================================

class DiscordTokenManager:
    """Advanced Discord token management with auto-refresh and QR login"""
    
    def __init__(self, callback_on_token_update: Optional[Callable] = None, shared_browser_handler = None):
        self.callback_on_token_update = callback_on_token_update
        self.shared_browser_handler = shared_browser_handler  # Use shared browser
        self.current_token = ""
        self.is_token_valid = False
        self.last_validation = None
        self.qr_login_active = False
        
        # Load saved token
        self.load_saved_token()
    
    def load_saved_token(self):
        """Load saved token from secure storage"""
        try:
            if os.path.exists("data/discord_token.json"):
                with open("data/discord_token.json", "r") as f:
                    data = json.load(f)
                    self.current_token = data.get("token", "")
                    self.last_validation = datetime.fromisoformat(data.get("last_validation", datetime.now().isoformat()))
        except Exception as e:
            print(f"Error loading saved token: {e}")
    
    def save_token(self, token: str):
        """Save token securely"""
        try:
            os.makedirs("data", exist_ok=True)
            data = {
                "token": token,
                "last_validation": datetime.now().isoformat()
            }
            with open("data/discord_token.json", "w") as f:
                json.dump(data, f)
            
            self.current_token = token
            self.is_token_valid = True
            self.last_validation = datetime.now()
            
            if self.callback_on_token_update:
                self.callback_on_token_update(token)
            
        except Exception as e:
            print(f"Error saving token: {e}")
    
    def validate_token(self, token: str = None) -> bool:
        """Validate Discord token"""
        test_token = token or self.current_token
        if not test_token:
            return False
        
        try:
            headers = {'authorization': test_token}
            response = requests.get('https://discord.com/api/v9/users/@me', headers=headers, timeout=10)
            
            if response.status_code == 200:
                self.is_token_valid = True
                self.last_validation = datetime.now()
                return True
            elif response.status_code == 401:
                self.is_token_valid = False
                return False
            else:
                return False
                
        except Exception as e:
            print(f"Token validation error: {e}")
            return False
    
    def auto_capture_token_from_browser(self) -> Optional[str]:
        """Auto-capture Discord token from browser using shared browser handler"""
        try:
            if not self.shared_browser_handler or not self.shared_browser_handler.initialized:
                print("❌ Shared browser handler not available or initialized")
                return None
            
            browser = self.shared_browser_handler.browser
            
            print("🔗 Navigating to Discord...")
            browser.get("https://discord.com/login")
            time.sleep(3)  # Keep reasonable wait for page load
            
            # Check if already logged in - faster check
            try:
                WebDriverWait(browser, 2).until(  # Reduced from 5 to 2 seconds - faster!
                    EC.any_of(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='app-']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='guilds-']")),
                        EC.url_contains("@me"),
                        EC.url_contains("channels")
                    )
                )
                print("✅ User already logged in, capturing token...")
                return self._extract_token_from_logged_in_session(browser)
                
            except:
                print("ℹ️ User not logged in, need to authenticate first")
                return None
            
        except Exception as e:
            print(f"Error capturing token from browser: {e}")
            return None
    
    def _extract_token_from_logged_in_session(self, browser) -> Optional[str]:
        """Extract token from already logged in session"""
        try:
            # Execute JavaScript to get token from localStorage
            script = """
            return (function() {
                try {
                    // Method 1: Direct localStorage access
                    const token = localStorage.getItem('token');
                    if (token) {
                        return token.replace(/["']/g, '');
                    }
                    
                    // Method 2: Try to get from webpackChunkdiscord_app
                    if (window.webpackChunkdiscord_app) {
                        const modules = window.webpackChunkdiscord_app.push([
                            [Math.random()], {}, req => {
                                for (const id in req.c) {
                                    if (req.c[id]?.exports?.default?.getToken) {
                                        return req.c[id].exports.default.getToken();
                                    }
                                    if (req.c[id]?.exports?.getToken) {
                                        return req.c[id].exports.getToken();
                                    }
                                }
                            }
                        ]);
                        if (modules) return modules;
                    }
                    
                    // Method 3: Search through all localStorage items
                    for (let i = 0; i < localStorage.length; i++) {
                        const key = localStorage.key(i);
                        if (key && key.includes('token')) {
                            const value = localStorage.getItem(key);
                            if (value && value.length > 50) {
                                return value.replace(/["']/g, '');
                            }
                        }
                    }
                    
                    return null;
                } catch (e) {
                    console.error('Token extraction error:', e);
                    return null;
                }
            })();
            """
            
            token = browser.execute_script(script)
            
            if token and len(token) > 50:  # Discord tokens are typically long
                # Validate token before using
                if self.validate_token(token):
                    self.save_token(token)
                    print("✅ Token captured and validated successfully!")
                    return token
                else:
                    print("❌ Captured token is invalid")
            else:
                print("❌ No valid token found in session")
            
            return None
            
        except Exception as e:
            print(f"Error extracting token: {e}")
            return None
    

    
    def start_qr_login(self) -> Optional[str]:
        """Start QR code login process using Discord's real QR code with shared browser"""
        try:
            if not self.shared_browser_handler or not self.shared_browser_handler.initialized:
                print("❌ Shared browser handler not available for QR login")
                return None
            
            browser = self.shared_browser_handler.browser
            
            print("🔗 Opening Discord login page for QR...")
            browser.get("https://discord.com/login")
            time.sleep(2)  # Reduced from 3 to 2 seconds - faster!
            
            # Check if already logged in first - faster check
            try:
                WebDriverWait(browser, 2).until(  # Reduced from 3 to 2 seconds
                    EC.any_of(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='app-']")),
                        EC.presence_of_element_located((By.CSS_SELECTOR, "[class*='guilds-']")),
                        EC.url_contains("@me"),
                        EC.url_contains("channels")
                    )
                )
                print("✅ User already logged in! Capturing token...")
                token = self._extract_token_from_logged_in_session(browser)
                return "ALREADY_LOGGED_IN" if token else None
                
            except:
                # Not logged in, proceed with QR code
                print("ℹ️ User not logged in, looking for QR code...")
            
            # Look for QR code element on the login page
            try:
                print("🔍 Looking for QR code on Discord login page...")
                
                # Wait for QR code to appear - try multiple selectors
                qr_element = None
                qr_selectors = [
                    "div[class*='qrCode-'] canvas",
                    "canvas[class*='qrCode']", 
                    "[data-testid='qr-code-canvas']",
                    "div[class*='qr'] canvas",
                    "canvas",
                    "img[alt*='QR']",
                    "div[class*='QR'] canvas"
                ]
                
                # Find QR element faster - reduced wait time
                for selector in qr_selectors:
                    try:
                        qr_element = WebDriverWait(browser, 3).until(  # Reduced from 5 to 3 seconds per selector
                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                        )
                        print(f"✅ Found QR element with selector: {selector}")
                        break
                    except:
                        continue
                
                if not qr_element:
                    print("❌ QR code element not found with any selector")
                    return None
                
                # Direct screenshot of QR element only - FASTER!
                qr_screenshot_path = "temp/discord_qr_code.png"
                os.makedirs("temp", exist_ok=True)
                
                print("📸 Taking direct QR element screenshot...")
                
                # Screenshot QR element directly - much faster than full page!
                qr_element.screenshot(qr_screenshot_path)
                
                print(f"✅ QR code captured directly: {qr_screenshot_path}")
                
                # Verify file was created and has reasonable size
                if os.path.exists(qr_screenshot_path):
                    file_size = os.path.getsize(qr_screenshot_path)
                    if file_size > 1000:  # At least 1KB
                        print(f"✅ QR image verified: {file_size} bytes")
                        
                        # Start monitoring for successful login
                        self.qr_login_active = True
                        self._start_qr_login_monitor(browser)
                        
                        return qr_screenshot_path
                    else:
                        print(f"⚠️ QR image too small: {file_size} bytes")
                        return None
                else:
                    print("❌ QR screenshot file not created")
                    return None
                    
            except Exception as e:
                print(f"❌ Error finding QR code: {e}")
                return None
            
        except Exception as e:
            print(f"❌ QR login error: {e}")
            return None
    
    def _start_qr_login_monitor(self, browser):
        """Monitor for successful QR login using shared browser"""
        def monitor_login():
            print("👀 Monitoring for QR login completion...")
            
            for i in range(60):  # Monitor for 60 seconds
                try:
                    if not self.qr_login_active:
                        break
                        
                    # Check if login completed (redirected to app)
                    current_url = browser.current_url
                    if "@me" in current_url or "channels" in current_url or "app" in current_url:
                        print("🎉 QR Login successful! Capturing token...")
                        
                        time.sleep(2)  # Wait for page to fully load
                        token = self._extract_token_from_logged_in_session(browser)
                        
                        if token:
                            print("✅ Token captured after QR login!")
                            if self.callback_on_token_update:
                                self.callback_on_token_update(token)
                        
                        self.qr_login_active = False
                        break
                        
                except Exception as e:
                    print(f"Monitor error: {e}")
                
                time.sleep(1)
            
            if self.qr_login_active:
                print("⏰ QR login monitoring timed out")
                self.qr_login_active = False
        
        # Start monitoring in background thread
        threading.Thread(target=monitor_login, daemon=True).start()
    
    def cleanup_browser(self):
        """Clean up browser resources - now handled by shared browser handler"""
        # Browser cleanup is handled by the shared browser handler
        pass

# ==============================================
# ENHANCED DISCORD MONITOR
# ==============================================

class EnhancedDiscordMonitor:
    """Enhanced Discord monitoring with 1-second intervals and robust parsing"""
    
    def __init__(self, token_manager: DiscordTokenManager, stock_callback: Callable):
        self.token_manager = token_manager
        self.stock_callback = stock_callback
        self.channel_id = '1364173983695765565'  # From config
        self.running = False
        self.thread = None
        self.current_stock = 0
        self.last_message = ""
        self.connection_errors = 0
        self.max_errors = 10
    
    def start_monitoring(self):
        """Start Discord monitoring thread"""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
    
    def stop_monitoring(self):
        """Stop Discord monitoring"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
    
    def _monitor_loop(self):
        """Main monitoring loop - runs every 1 second"""
        while self.running:
            try:
                if self._check_for_stock_update():
                    self.connection_errors = 0
                else:
                    self.connection_errors += 1
                    
                    # If too many errors, try to refresh token
                    if self.connection_errors >= self.max_errors:
                        self._attempt_token_refresh()
                        self.connection_errors = 0
                
                time.sleep(1.0)  # 1 second interval as requested
                
            except Exception as e:
                print(f"Monitor error: {e}")
                time.sleep(1.0)
    
    def _check_for_stock_update(self) -> bool:
        """Check Discord for stock updates"""
        try:
            if not self.token_manager.current_token:
                return False
            
            headers = {'authorization': self.token_manager.current_token}
            url = f'https://discord.com/api/v9/channels/{self.channel_id}/messages?limit=1'
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 401:
                # Token expired, trigger refresh
                self._attempt_token_refresh()
                return False
            
            if response.status_code != 200:
                return False
            
            data = response.json()
            if not data:
                return True
            
            message = data[0]
            content = message.get('content', '')
            
            if content != self.last_message:
                self.last_message = content
                new_stock = self._parse_stock(content)
                
                if new_stock is not None and new_stock != self.current_stock:
                    self.current_stock = new_stock
                    self.stock_callback(new_stock, content)
            
            return True
            
        except Exception as e:
            print(f"Stock check error: {e}")
            return False
    
    def _parse_stock(self, message: str) -> Optional[int]:
        """Parse stock from Discord message with enhanced patterns"""
        if not message:
            return None
        
        # Multiple patterns to catch different formats
        patterns = [
            r'(\d+)\s*ROBUX',
            r'(\d+)\s*robux',
            r'Stock[:\s]*(\d+)',
            r'Available[:\s]*(\d+)',
            r'Balance[:\s]*(\d+)',
            r'We currently have\s*(\d+)',
            r'(\d{1,8})\s*R(?:OBUX|obux)'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, message, re.IGNORECASE)
            for match in matches:
                try:
                    stock = int(match.group(1))
                    if 0 <= stock <= 50000000:  # Reasonable range
                        return stock
                except (ValueError, IndexError):
                    continue
        
        return None
    
    def _attempt_token_refresh(self):
        """Attempt to refresh Discord token"""
        print("Attempting token refresh...")
        
        # Try auto-capture first
        new_token = self.token_manager.auto_capture_token_from_browser()
        
        if not new_token:
            # Token refresh failed, notify user
            if self.stock_callback:
                self.stock_callback(-1, "TOKEN_REFRESH_NEEDED")

# ==============================================
# ENHANCED BROWSER HANDLER
# ==============================================

class EnhancedBrowserHandler:
    """Enhanced browser handler with human-like typing and better error handling"""
    
    def __init__(self):
        self.browser = None
        self.initialized = False
        self.main_window = None
    
    def initialize(self) -> bool:
        """Initialize browser with existing Edge profile"""
        try:
            self._cleanup_existing()
            
            options = Options()
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.110 Safari/537.36 Edg/96.0.1054.62")
            
            # Use existing Edge profile with user data - CRITICAL FOR DISCORD LOGIN!
            profile_path = r"C:\Users\Ardhan P.K\AppData\Local\Microsoft\Edge\User Data"
            if os.path.exists(os.path.join(profile_path, "Default")):
                options.add_argument(f"--user-data-dir={profile_path}")
                options.add_argument("--profile-directory=Default")
                print("✅ Using existing Edge profile with user data for browser handler")
            else:
                print("⚠️ Edge profile not found, using clean browser")
            
            # Find driver
            driver_paths = [
                r"C:\WebDrivers\msedgedriver.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedgedriver.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedgedriver.exe"
            ]
            
            driver_path = None
            for path in driver_paths:
                if os.path.exists(path):
                    driver_path = path
                    break
            
            if not driver_path:
                print("❌ Edge WebDriver not found")
                return False
            
            service = Service(driver_path)
            self.browser = webdriver.Edge(service=service, options=options)
            
            # Anti-detection
            self.browser.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    })
                '''
            })
            
            self.main_window = self.browser.current_window_handle
            self.initialized = True
            
            print("✅ Browser initialized with existing profile")
            return True
            
        except Exception as e:
            print(f"Browser init error: {e}")
            return False
    
    def _cleanup_existing(self):
        """Clean up existing browser processes"""
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and proc.info['name'].lower() == 'msedge.exe':
                try:
                    proc.kill()
                    time.sleep(1)
                except:
                    pass
    
    def process_order_item(self, order: Order, item: OrderItem) -> Dict[str, Any]:
        """Process single order item with enhanced form filling"""
        if not self.initialized:
            return {'success': False, 'message': 'Browser not initialized'}
        
        try:
            # Open new tab
            self.browser.execute_script("window.open('');")
            self.browser.switch_to.window(self.browser.window_handles[-1])
            
            # Navigate to Sirhurt
            self.browser.get('https://sirhurt.net/autobuy/buyrobux.php')
            time.sleep(3)
            
            wait = WebDriverWait(self.browser, 15)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            
            # Find form inputs
            inputs = wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, "form-control")))
            
            if len(inputs) < 5:
                raise Exception(f"Expected 5 form inputs, found {len(inputs)}")
            
            # Fill form with human-like typing
            self._human_type(inputs[0], order.session_key)
            time.sleep(random.uniform(0.5, 1.0))
            
            self._human_type(inputs[1], order.robux_key)
            time.sleep(random.uniform(0.5, 1.0))
            
            self._human_type(inputs[2], order.username)
            time.sleep(random.uniform(0.5, 1.0))
            
            self._human_type(inputs[3], item.link)
            time.sleep(random.uniform(0.5, 1.0))
            
            # Amount field - use original amount, not required amount
            inputs[4].clear()
            time.sleep(0.2)
            self._human_type(inputs[4], str(item.amount))
            time.sleep(random.uniform(0.5, 1.0))
            
            # Submit
            submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Redeem Key')]")))
            submit_btn.click()
            time.sleep(5)
            
            # Parse result
            page_source = self.browser.page_source
            result = self._parse_result(page_source, item.amount)
            
            return result
            
        except Exception as e:
            return {'success': False, 'message': f'Processing error: {str(e)}'}
        
        finally:
            try:
                self.browser.close()
                self.browser.switch_to.window(self.main_window)
            except:
                pass
    
    def _human_type(self, element, text: str):
        """Human-like typing with random delays"""
        try:
            element.clear()
            for char in text:
                element.send_keys(char)
                time.sleep(random.uniform(0.03, 0.05))  # 30-50ms per character as requested
        except:
            element.send_keys(text)
    
    def _parse_result(self, page_text: str, expected_amount: int) -> Dict[str, Any]:
        """Enhanced result parsing with better numerical extraction"""
        try:
            # Success patterns with typo from original
            success_patterns = [
                r'Successfully gave user\s+(\d+)',
                r'Sucessfully gave user\s+(\d+)',  # Note: typo in original
                r'Thanks for purchasing.*?(\d+)',
                r'sent\s+(\d+)\s+robux',
            ]
            
            for pattern in success_patterns:
                matches = re.finditer(pattern, page_text, re.IGNORECASE)
                for match in matches:
                    try:
                        sent_amount = int(match.group(1))
                        
                        # Check for remaining balance
                        remaining_match = re.search(r'You have\s+(\d+)\s+remaining ROBUX', page_text, re.IGNORECASE)
                        remaining = int(remaining_match.group(1)) if remaining_match else 0
                        
                        return {
                            'success': True,
                            'sent_amount': sent_amount,
                            'remaining_amount': max(0, expected_amount - sent_amount),
                            'message': f'Successfully sent {sent_amount} ROBUX' + (f' (Remaining: {remaining})' if remaining > 0 else ''),
                            'partial': sent_amount < expected_amount
                        }
                    except (ValueError, IndexError):
                        continue
            
            # Error patterns
            error_patterns = [
                (r'Our systems experienced an issue', 'System issue'),
                (r'We currently have\s+(\d+)\s+ROBUX in stock', 'Insufficient stock'),
                (r'error', 'Generic error'),
                (r'invalid', 'Invalid input'),
                (r'not enough', 'Not enough balance'),
                (r'captcha', 'Captcha required')
            ]
            
            for pattern, message in error_patterns:
                if re.search(pattern, page_text, re.IGNORECASE):
                    return {'success': False, 'message': message, 'sent_amount': 0}
            
            return {'success': False, 'message': 'Unknown response format', 'sent_amount': 0}
            
        except Exception as e:
            return {'success': False, 'message': f'Parse error: {str(e)}', 'sent_amount': 0}
    
    def cleanup(self):
        """Clean up browser resources"""
        if self.browser:
            try:
                self.browser.quit()
            except:
                pass
            self.browser = None
        self.initialized = False

# ==============================================
# ENHANCED DATA MANAGER
# ==============================================

class EnhancedDataManager:
    """Enhanced data manager with SQLite and atomic operations"""
    
    def __init__(self):
        self.db_path = "data/sirhurt_enhanced.db"
        self.ensure_directories()
        self.init_database()
    
    def ensure_directories(self):
        """Ensure required directories exist"""
        os.makedirs("data", exist_ok=True)
        os.makedirs("backup", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
    
    def init_database(self):
        """Initialize SQLite database with proper schema"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Orders table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS orders (
                    id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    session_key TEXT NOT NULL,
                    robux_key TEXT NOT NULL,
                    status TEXT DEFAULT 'waiting',
                    priority INTEGER DEFAULT 1,
                    created_at TIMESTAMP,
                    total_sent INTEGER DEFAULT 0,
                    retry_count INTEGER DEFAULT 0,
                    total_required_robux INTEGER DEFAULT 0
                )
            ''')
            
            # Order items table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL,
                    link TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    resend_count INTEGER DEFAULT 1,
                    sent_amount INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'waiting',
                    retry_count INTEGER DEFAULT 0,
                    last_error TEXT DEFAULT '',
                    required_robux INTEGER DEFAULT 0,
                    FOREIGN KEY (order_id) REFERENCES orders (id)
                )
            ''')
            
            # Logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    level TEXT NOT NULL,
                    message TEXT NOT NULL,
                    source TEXT DEFAULT 'System'
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Database init error: {e}")
    
    def save_order(self, order: Order) -> bool:
        """Save order with atomic transaction"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert order
            cursor.execute('''
                INSERT OR REPLACE INTO orders 
                (id, username, session_key, robux_key, status, priority, created_at, total_sent, retry_count, total_required_robux)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                order.id, order.username, order.session_key, order.robux_key,
                order.status.value, order.priority, order.created_at,
                order.total_sent, order.retry_count, order.total_required_robux
            ))
            
            # Delete existing items for this order
            cursor.execute('DELETE FROM order_items WHERE order_id = ?', (order.id,))
            
            # Insert items
            for item in order.items:
                cursor.execute('''
                    INSERT INTO order_items 
                    (order_id, link, amount, resend_count, sent_amount, status, retry_count, last_error, required_robux)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    order.id, item.link, item.amount, item.resend_count,
                    item.sent_amount, item.status.value, item.retry_count,
                    item.last_error, item.required_robux
                ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"Save order error: {e}")
            return False
    
    def load_orders(self) -> List[Order]:
        """Load all orders from database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get orders
            cursor.execute('SELECT * FROM orders ORDER BY priority ASC')
            order_rows = cursor.fetchall()
            
            orders = []
            for row in order_rows:
                order_id = row[0]
                
                # Get items for this order
                cursor.execute('SELECT * FROM order_items WHERE order_id = ? ORDER BY id', (order_id,))
                item_rows = cursor.fetchall()
                
                items = []
                for item_row in item_rows:
                    item = OrderItem(
                        link=item_row[2],
                        amount=item_row[3],
                        resend_count=item_row[4],
                        sent_amount=item_row[5],
                        status=ItemStatus(item_row[6]),
                        retry_count=item_row[7],
                        last_error=item_row[8],
                        required_robux=item_row[9]
                    )
                    items.append(item)
                
                order = Order(
                    id=row[0],
                    username=row[1],
                    session_key=row[2],
                    robux_key=row[3],
                    items=items,
                    status=OrderStatus(row[4]),
                    priority=row[5],
                    created_at=datetime.fromisoformat(row[6]) if row[6] else datetime.now(),
                    total_sent=row[7],
                    retry_count=row[8],
                    total_required_robux=row[9]
                )
                
                orders.append(order)
            
            conn.close()
            return orders
            
        except Exception as e:
            print(f"Load orders error: {e}")
            return []
    
    def delete_order(self, order_id: str) -> bool:
        """Delete order and its items"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('DELETE FROM order_items WHERE order_id = ?', (order_id,))
            cursor.execute('DELETE FROM orders WHERE id = ?', (order_id,))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"Delete order error: {e}")
            return False
    
    def log_message(self, level: LogLevel, message: str, source: str = "System"):
        """Log message to database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO logs (level, message, source)
                VALUES (?, ?, ?)
            ''', (level.value, message, source))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Log error: {e}")
    
    def get_logs(self, limit: int = 1000) -> List[Dict]:
        """Get recent logs"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM logs ORDER BY timestamp DESC LIMIT ?', (limit,))
            rows = cursor.fetchall()
            
            logs = []
            for row in rows:
                logs.append({
                    'timestamp': row[1],
                    'level': row[2],
                    'message': row[3],
                    'source': row[4]
                })
            
            conn.close()
            return logs
            
        except Exception as e:
            print(f"Get logs error: {e}")
            return []

# ==============================================
# ENHANCED QUEUE MANAGER
# ==============================================

class EnhancedQueueManager:
    """Enhanced queue manager with eligibility-based auto-processing"""
    
    def __init__(self, data_manager: EnhancedDataManager, browser_handler: EnhancedBrowserHandler):
        self.data_manager = data_manager
        self.browser_handler = browser_handler
        self.current_stock = 0
        self.is_running = False
        self.is_paused = False
        self.processing_thread = None
        
        # Configuration
        self.delay_between_items = 60  # Default 60 seconds
        self.max_retries = 3
        
        # Callbacks
        self.status_callback = None
        self.progress_callback = None
        
        # Current processing state
        self.current_order = None
        self.current_item = None
        
    def set_callbacks(self, status_callback: Callable = None, progress_callback: Callable = None):
        """Set callback functions for status updates"""
        self.status_callback = status_callback
        self.progress_callback = progress_callback
        
    def update_stock(self, new_stock: int):
        """Update current stock and trigger processing if needed"""
        self.current_stock = new_stock
        
        if self.is_running and not self.is_paused:
            # Check if any orders became eligible
            self._check_eligibility_and_process()
    
    def start_processing(self) -> bool:
        """Start queue processing"""
        if self.is_running:
            return True
            
        if not self.browser_handler.initialized:
            self._log_status("ERROR", "Browser not initialized")
            return False
            
        self.is_running = True
        self.is_paused = False
        
        # Start processing thread
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()
        
        self._log_status("INFO", "Queue processing started")
        return True
    
    def pause_processing(self):
        """Pause processing"""
        self.is_paused = True
        self._log_status("INFO", "Queue processing paused")
    
    def resume_processing(self):  
        """Resume processing"""
        self.is_paused = False
        self._log_status("INFO", "Queue processing resumed")
    
    def stop_processing(self):
        """Stop processing"""
        self.is_running = False
        self.is_paused = False
        
        if self.processing_thread:
            self.processing_thread.join(timeout=2)
            
        self.current_order = None
        self.current_item = None
        self._log_status("INFO", "Queue processing stopped")
    
    def _processing_loop(self):
        """Main processing loop"""
        while self.is_running:
            try:
                if not self.is_paused:
                    self._process_next_eligible_order()
                
                # Wait before next iteration
                time.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                self._log_status("ERROR", f"Processing loop error: {e}")
                time.sleep(10)  # Wait longer on error
    
    def _check_eligibility_and_process(self):
        """Check for eligible orders and process them"""
        if self.is_paused or not self.is_running:
            return
            
        # This will be called when stock updates
        # The main processing loop will handle the actual processing
        pass
    
    def _process_next_eligible_order(self):
        """Process next eligible order"""
        try:
            orders = self.data_manager.load_orders()
            
            # Filter and sort orders
            eligible_orders = []
            for order in orders:
                if order.status in [OrderStatus.WAITING, OrderStatus.ELIGIBLE, OrderStatus.PARTIAL]:
                    if order.check_eligibility(self.current_stock):
                        eligible_orders.append(order)
            
            if not eligible_orders:
                return
            
            # Sort by priority (lower number = higher priority)
            eligible_orders.sort(key=lambda x: x.priority)
            
            # Process first eligible order
            order = eligible_orders[0]
            self._process_order(order)
            
        except Exception as e:
            self._log_status("ERROR", f"Process next order error: {e}")
    
    def _process_order(self, order: Order):
        """Process a single order"""
        try:
            self.current_order = order
            
            # Update order status to processing
            order.status = OrderStatus.PROCESSING
            self.data_manager.save_order(order)
            
            self._log_status("INFO", f"Processing order for {order.username}")
            
            # Process each item in the order
            items_processed = 0
            items_success = 0
            
            for item in order.items:
                if not self.is_running or self.is_paused:
                    break
                    
                # Check if item is eligible based on current stock
                if self.current_stock >= item.required_robux:
                    self.current_item = item
                    result = self._process_item(order, item)
                    
                    items_processed += 1
                    
                    if result.get('success', False):
                        items_success += 1
                        item.status = ItemStatus.SUCCESS
                        item.sent_amount = result.get('sent_amount', item.amount)
                        
                        # Update stock (subtract what was actually sent)
                        sent_amount = result.get('sent_amount', item.amount)
                        required_robux = math.ceil(sent_amount / 0.7)  # Calculate actual robux used
                        self.current_stock = max(0, self.current_stock - required_robux)
                        
                        self._log_status("SUCCESS", f"Item processed successfully: {sent_amount} ROBUX sent to {order.username}")
                        
                    elif result.get('partial', False):
                        item.status = ItemStatus.PARTIAL
                        item.sent_amount = result.get('sent_amount', 0)
                        items_success += 0.5  # Partial success
                        
                        self._log_status("WARNING", f"Partial success: {result.get('message', 'Unknown')}")
                        
                    else:
                        item.status = ItemStatus.ERROR
                        item.last_error = result.get('message', 'Unknown error')
                        item.retry_count += 1
                        
                        self._log_status("ERROR", f"Item failed: {result.get('message', 'Unknown error')}")
                    
                    # Update progress
                    if self.progress_callback:
                        total_items = len(order.items)
                        self.progress_callback(order.__dict__, int(items_success), total_items)
                    
                    # Save progress
                    self.data_manager.save_order(order)
                    
                    # Delay between items (configurable)
                    if self.is_running and not self.is_paused:
                        self._log_status("INFO", f"Waiting {self.delay_between_items}s before next item...")
                        time.sleep(self.delay_between_items)
            
            # Update final order status
            if items_success == len(order.items):
                order.status = OrderStatus.SUCCESS
                self._log_status("SUCCESS", f"Order completed successfully for {order.username}")
            elif items_success > 0:
                order.status = OrderStatus.PARTIAL
                self._log_status("WARNING", f"Order partially completed for {order.username}")
            else:
                order.status = OrderStatus.ERROR
                self._log_status("ERROR", f"Order failed for {order.username}")
            
            # Save final order state
            self.data_manager.save_order(order)
            
        except Exception as e:
            self._log_status("ERROR", f"Order processing error: {e}")
            if order:
                order.status = OrderStatus.ERROR
                self.data_manager.save_order(order)
        
        finally:
            self.current_order = None
            self.current_item = None
    
    def _process_item(self, order: Order, item: OrderItem) -> Dict[str, Any]:
        """Process a single item"""
        try:
            self._log_status("INFO", f"Processing item: {item.amount} ROBUX for {order.username}")
            
            # Update item status
            item.status = ItemStatus.PROCESSING
            self.data_manager.save_order(order)
            
            # Process with browser handler
            result = self.browser_handler.process_order_item(order, item)
            
            return result
            
        except Exception as e:
            return {'success': False, 'message': f'Item processing error: {str(e)}'}
    
    def _log_status(self, level: str, message: str):
        """Log status message"""
        if self.status_callback:
            self.status_callback(message, level)
        
        # Also log to data manager
        try:
            log_level = LogLevel(level)
            self.data_manager.log_message(log_level, message, "QueueManager")
        except:
            pass  # Ignore logging errors
    
    def get_current_status(self) -> Dict[str, Any]:
        """Get current processing status"""
        return {
            'is_running': self.is_running,
            'is_paused': self.is_paused,
            'current_stock': self.current_stock,
            'current_order': self.current_order.username if self.current_order else None,
            'current_item': {
                'link': self.current_item.link,
                'amount': self.current_item.amount
            } if self.current_item else None
        }