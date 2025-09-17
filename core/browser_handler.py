"""
Enhanced browser automation handler with improved reliability and error handling
"""
import os
import time
import subprocess
import psutil
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from typing import Optional, Dict, Any, Tuple
from utils.logger import Logger
from core.response_parser import ResponseParser

class BrowserHandler:
    """Enhanced browser automation with recovery and error handling"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = Logger("BrowserHandler")
        self.response_parser = ResponseParser()
        
        self.browser = None
        self.is_initialized = False
        self.initialization_attempts = 0
        self.max_init_attempts = 3
        
        # Browser state
        self.main_window_handle = None
        self.current_tab_count = 0
    
    def initialize_browser(self) -> bool:
        """Initialize browser with error handling and validation"""
        self.initialization_attempts += 1
        
        if self.initialization_attempts > self.max_init_attempts:
            self.logger.error(f"Max initialization attempts ({self.max_init_attempts}) exceeded")
            return False
        
        try:
            # Clean up any existing browser
            self.cleanup_browser()
            
            # Validate driver path
            driver_path = self.config.get('driver_path', '')
            if not os.path.exists(driver_path):
                self.logger.error(f"WebDriver not found at: {driver_path}")
                return False
            
            # Check driver and browser version compatibility
            if not self._check_version_compatibility():
                self.logger.warning("Browser/driver version mismatch detected")
            
            # Setup browser options
            options = self._create_browser_options()
            service = Service(driver_path)
            
            # Create browser instance
            self.logger.info("Creating browser instance...")
            self.browser = webdriver.Edge(service=service, options=options)
            
            # Configure timeouts
            self.browser.set_page_load_timeout(self.config.get('page_load_timeout', 30))
            self.browser.implicitly_wait(self.config.get('implicit_wait', 10))
            
            # Store main window handle
            self.main_window_handle = self.browser.current_window_handle
            self.current_tab_count = len(self.browser.window_handles)
            
            self.is_initialized = True
            self.initialization_attempts = 0
            self.logger.success("Browser initialized successfully")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize browser (attempt {self.initialization_attempts}): {str(e)}")
            self.cleanup_browser()
            
            # Retry with delay
            if self.initialization_attempts < self.max_init_attempts:
                self.logger.info(f"Retrying browser initialization in 5 seconds...")
                time.sleep(5)
                return self.initialize_browser()
            
            return False
    
    def _create_browser_options(self) -> Options:
        """Create browser options with optimal settings"""
        options = Options()
        
        # User profile settings
        user_data_dir = self.config.get('user_data_dir', '')
        profile_directory = self.config.get('profile_directory', 'Default')
        
        if os.path.exists(os.path.join(user_data_dir, profile_directory)):
            options.add_argument(f"--user-data-dir={user_data_dir}")
            options.add_argument(f"--profile-directory={profile_directory}")
            self.logger.info(f"Using browser profile: {user_data_dir}\\{profile_directory}")
        else:
            self.logger.warning(f"Profile not found, using new profile")
        
        # Performance and stability options
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-software-rasterizer")
        options.add_argument("--start-maximized")
        options.add_argument("--log-level=3")
        options.add_argument("--disable-web-security")
        options.add_argument("--disable-features=VizDisplayCompositor")
        
        # Additional stability options
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        return options
    
    def _check_version_compatibility(self) -> bool:
        """Check Edge browser and driver version compatibility"""
        try:
            driver_path = self.config.get('driver_path', '')
            
            # Get Edge version
            result = subprocess.run(
                ["reg", "query", r"HKEY_CURRENT_USER\\Software\\Microsoft\\Edge\\BLBeacon", "/v", "version"],
                capture_output=True, text=True
            )
            
            edge_version = None
            if result.returncode == 0:
                import re
                match = re.search(r"version\\s+REG_SZ\\s+([\\d.]+)", result.stdout)
                if match:
                    edge_version = match.group(1)
            
            # Get driver version
            result = subprocess.run([driver_path, "--version"], capture_output=True, text=True)
            driver_version = None
            if result.returncode == 0:
                import re
                match = re.search(r"(\\d+\\.\\d+\\.\\d+\\.\\d+)", result.stdout)
                if match:
                    driver_version = match.group(1)
            
            if edge_version and driver_version:
                edge_major = edge_version.split('.')[0]
                driver_major = driver_version.split('.')[0]
                
                if edge_major == driver_major:
                    self.logger.success(f"Version compatibility OK: Edge {edge_version} / Driver {driver_version}")
                    return True
                else:
                    self.logger.warning(f"Version mismatch: Edge {edge_version} / Driver {driver_version}")
                    return False
            
            return True  # Assume OK if we can't check
            
        except Exception as e:
            self.logger.warning(f"Could not check version compatibility: {str(e)}")
            return True
    
    def submit_order(self, order_data: Dict[str, Any], item_data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit order for a specific item"""
        if not self.is_initialized or not self.browser:
            self.logger.error("Browser not initialized")
            return {'success': False, 'error': 'Browser not initialized'}
        
        try:
            # Open new tab for this transaction
            self.browser.execute_script("window.open('about:blank', '_blank');")
            new_handles = self.browser.window_handles
            self.browser.switch_to.window(new_handles[-1])
            
            self.logger.info(f"Processing item for {order_data['username']}: {item_data['link']}")
            
            # Navigate to Sirhurt page
            self.browser.get('https://sirhurt.net/autobuy/buyrobux.php')
            
            # Wait for page to load
            wait = WebDriverWait(self.browser, 15)
            
            # Wait for form to be present
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "form")))
            
            # Fill form fields
            success = self._fill_form_fields(order_data, item_data, wait)
            if not success:
                return {'success': False, 'error': 'Failed to fill form fields'}
            
            # Submit form
            submit_result = self._submit_form(wait)
            if not submit_result['success']:
                return submit_result
            
            # Parse response
            response_data = self._parse_submission_response(item_data['amount'])
            
            # Close current tab and return to main
            self._close_current_tab()
            
            return response_data
            
        except Exception as e:
            self.logger.error(f"Error submitting order: {str(e)}")
            self._close_current_tab()
            return {'success': False, 'error': str(e)}
    
    def _fill_form_fields(self, order_data: Dict[str, Any], item_data: Dict[str, Any], wait: WebDriverWait) -> bool:
        """Fill form fields with order data"""
        try:
            # Wait for form controls to be present
            form_controls = wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, "form-control")))
            
            if len(form_controls) < 5:
                self.logger.error(f"Expected 5 form fields, found {len(form_controls)}")
                return False
            
            # Fill fields in order: session_key, robux_key, username, item_link, amount
            fields_data = [
                ('Session Key', order_data.get('session_key', '')),
                ('Robux Key', order_data.get('robux_key', '')),
                ('Username', order_data.get('username', '')),
                ('Item Link', item_data.get('link', '')),
                ('Amount', str(item_data.get('amount', '')))
            ]
            
            for i, (field_name, value) in enumerate(fields_data):
                try:
                    field = form_controls[i]
                    field.clear()
                    field.send_keys(value)
                    self.logger.debug(f"Filled {field_name}: {value[:20]}...")
                except Exception as e:
                    self.logger.error(f"Failed to fill {field_name}: {str(e)}")
                    return False
            
            return True
            
        except TimeoutException:
            self.logger.error("Timeout waiting for form fields")
            return False
        except Exception as e:
            self.logger.error(f"Error filling form fields: {str(e)}")
            return False
    
    def _submit_form(self, wait: WebDriverWait) -> Dict[str, Any]:
        """Submit the form and handle captcha/errors"""
        try:
            # Look for submit button
            submit_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Redeem Key')]")))
            
            # Check for captcha
            captcha_element = self.browser.find_elements(By.CLASS_NAME, "g-recaptcha")
            if captcha_element:
                self.logger.warning("CAPTCHA detected - manual intervention may be required")
                # TODO: Add captcha handling logic
            
            # Click submit
            submit_button.click()
            self.logger.info("Form submitted")
            
            # Wait for response (either success page or error)
            time.sleep(3)  # Give time for submission to process
            
            return {'success': True}
            
        except TimeoutException:
            self.logger.error("Timeout waiting for submit button")
            return {'success': False, 'error': 'Submit button not found'}
        except Exception as e:
            self.logger.error(f"Error submitting form: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def _parse_submission_response(self, expected_amount: int) -> Dict[str, Any]:
        """Parse the response after form submission"""
        try:
            # Wait a bit for page to fully load
            time.sleep(2)
            
            # Get page HTML
            html_content = self.browser.page_source
            
            # Validate response
            is_valid, validation_msg = self.response_parser.validate_response_format(html_content)
            if not is_valid:
                self.logger.warning(f"Response validation failed: {validation_msg}")
            
            # Parse response
            result = self.response_parser.parse_response(html_content, expected_amount)
            
            # Add debug info
            if not result['success']:
                debug_info = self.response_parser.extract_debug_info(html_content)
                self.logger.debug(f"Response debug info: {debug_info}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error parsing response: {str(e)}")
            return {
                'success': False,
                'sent_amount': 0,
                'remaining_amount': 0,
                'message': f'Response parse error: {str(e)}',
                'error_type': 'parse_error'
            }
    
    def _close_current_tab(self):
        """Close current tab and return to main window"""
        try:
            current_handles = self.browser.window_handles
            
            if len(current_handles) > 1:
                self.browser.close()  # Close current tab
                self.browser.switch_to.window(self.main_window_handle)
                self.logger.debug("Closed tab and returned to main window")
            else:
                self.logger.debug("Only main window open, staying on current tab")
                
        except Exception as e:
            self.logger.warning(f"Error closing tab: {str(e)}")
            # Try to switch to main window anyway
            try:
                self.browser.switch_to.window(self.main_window_handle)
            except:
                pass
    
    def cleanup_browser(self):
        """Clean up browser instance and processes"""
        self.is_initialized = False
        
        if self.browser:
            try:
                self.browser.quit()
                self.logger.info("Browser closed")
            except Exception as e:
                self.logger.warning(f"Error closing browser: {str(e)}")
            
            self.browser = None
            self.main_window_handle = None
        
        # Kill any lingering Edge processes
        self._kill_lingering_processes()
    
    def _kill_lingering_processes(self):
        """Kill any lingering Edge processes"""
        try:
            for process in psutil.process_iter(['pid', 'name']):
                if process.info['name'] and 'msedge.exe' in process.info['name'].lower():
                    try:
                        process.kill()
                        self.logger.debug(f"Killed lingering Edge process: {process.info['pid']}")
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
        except Exception as e:
            self.logger.debug(f"Error killing processes: {str(e)}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get browser status information"""
        status = {
            'initialized': self.is_initialized,
            'browser_alive': False,
            'window_count': 0,
            'current_url': 'Unknown',
            'initialization_attempts': self.initialization_attempts
        }
        
        if self.browser:
            try:
                status['browser_alive'] = True
                status['window_count'] = len(self.browser.window_handles)
                status['current_url'] = self.browser.current_url
            except Exception:
                status['browser_alive'] = False
        
        return status
    
    def recover_browser(self) -> bool:
        """Attempt to recover from browser errors"""
        self.logger.info("Attempting browser recovery...")
        
        # Clean up current instance
        self.cleanup_browser()
        
        # Wait a moment
        time.sleep(2)
        
        # Reinitialize
        return self.initialize_browser()