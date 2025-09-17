"""
Input validation and quality control functions
"""
import re
from typing import Dict, List, Tuple, Optional
from urllib.parse import urlparse

class InputValidator:
    """Comprehensive input validation for all form fields"""
    
    @staticmethod
    def validate_username(username: str) -> Tuple[bool, str]:
        """Validate Roblox username"""
        if not username or not username.strip():
            return False, "Username cannot be empty"
        
        username = username.strip()
        
        # Roblox username rules
        if len(username) < 3 or len(username) > 20:
            return False, "Username must be 3-20 characters long"
        
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return False, "Username can only contain letters, numbers, and underscores"
        
        if username.startswith('_') or username.endswith('_'):
            return False, "Username cannot start or end with underscore"
        
        if '__' in username:
            return False, "Username cannot contain consecutive underscores"
        
        return True, "Valid username"
    
    @staticmethod
    def validate_session_key(session_key: str) -> Tuple[bool, str]:
        """Validate session key format"""
        if not session_key or not session_key.strip():
            return False, "Session key cannot be empty"
        
        session_key = session_key.strip()
        
        # Basic validation - session keys are typically long alphanumeric strings
        if len(session_key) < 10:
            return False, "Session key appears to be too short"
        
        # Check for basic format (letters, numbers, some special chars)
        if not re.match(r'^[a-zA-Z0-9+/=_-]+$', session_key):
            return False, "Session key contains invalid characters"
        
        return True, "Valid session key"
    
    @staticmethod
    def validate_robux_key(robux_key: str) -> Tuple[bool, str]:
        """Validate robux key format"""
        if not robux_key or not robux_key.strip():
            return False, "Robux key cannot be empty"
        
        robux_key = robux_key.strip()
        
        # Basic validation for robux keys
        if len(robux_key) < 8:
            return False, "Robux key appears to be too short"
        
        # Check for basic alphanumeric format
        if not re.match(r'^[a-zA-Z0-9-]+$', robux_key):
            return False, "Robux key contains invalid characters"
        
        return True, "Valid robux key"
    
    @staticmethod
    def validate_item_link(item_link: str) -> Tuple[bool, str]:
        """Validate Roblox item link"""
        if not item_link or not item_link.strip():
            return False, "Item link cannot be empty"
        
        item_link = item_link.strip()
        
        # Parse URL
        try:
            parsed = urlparse(item_link)
        except Exception:
            return False, "Invalid URL format"
        
        # Check if it's a valid Roblox URL
        if parsed.netloc.lower() not in ['www.roblox.com', 'roblox.com']:
            return False, "Must be a valid Roblox.com URL"
        
        # Check if it's a catalog item
        if not parsed.path.startswith('/catalog/'):
            return False, "Must be a Roblox catalog item URL"
        
        # Extract item ID
        path_parts = parsed.path.split('/')
        if len(path_parts) < 3:
            return False, "Invalid catalog URL format"
        
        try:
            item_id = int(path_parts[2])
            if item_id <= 0:
                return False, "Invalid item ID"
        except ValueError:
            return False, "Invalid item ID in URL"
        
        return True, f"Valid item link (ID: {item_id})"
    
    @staticmethod
    def validate_amount(amount: str, min_amount: int = 1, max_amount: int = 1000000) -> Tuple[bool, str]:
        """Validate robux amount"""
        if not amount or not str(amount).strip():
            return False, "Amount cannot be empty"
        
        try:
            amount_int = int(str(amount).strip())
        except ValueError:
            return False, "Amount must be a valid number"
        
        if amount_int < min_amount:
            return False, f"Amount must be at least {min_amount}"
        
        if amount_int > max_amount:
            return False, f"Amount cannot exceed {max_amount}"
        
        return True, f"Valid amount: {amount_int}"
    
    @staticmethod
    def validate_min_fee(min_fee: str, min_value: int = 1, max_value: int = 1000000) -> Tuple[bool, str]:
        """Validate minimum fee"""
        if not min_fee or not str(min_fee).strip():
            return False, "Minimum fee cannot be empty"
        
        try:
            fee_int = int(str(min_fee).strip())
        except ValueError:
            return False, "Minimum fee must be a valid number"
        
        if fee_int < min_value:
            return False, f"Minimum fee must be at least {min_value}"
        
        if fee_int > max_value:
            return False, f"Minimum fee cannot exceed {max_value}"
        
        return True, f"Valid minimum fee: {fee_int}"
    
    @staticmethod
    def validate_order_data(order_data: Dict) -> Tuple[bool, List[str]]:
        """Validate complete order data"""
        errors = []
        
        # Validate username
        if 'username' in order_data:
            valid, msg = InputValidator.validate_username(order_data['username'])
            if not valid:
                errors.append(f"Username: {msg}")
        else:
            errors.append("Username is required")
        
        # Validate session key
        if 'session_key' in order_data:
            valid, msg = InputValidator.validate_session_key(order_data['session_key'])
            if not valid:
                errors.append(f"Session Key: {msg}")
        else:
            errors.append("Session Key is required")
        
        # Validate robux key
        if 'robux_key' in order_data:
            valid, msg = InputValidator.validate_robux_key(order_data['robux_key'])
            if not valid:
                errors.append(f"Robux Key: {msg}")
        else:
            errors.append("Robux Key is required")
        
        # Validate items
        if 'items' in order_data and isinstance(order_data['items'], list):
            if not order_data['items']:
                errors.append("At least one item is required")
            else:
                for i, item in enumerate(order_data['items']):
                    # Validate item link
                    if 'link' in item:
                        valid, msg = InputValidator.validate_item_link(item['link'])
                        if not valid:
                            errors.append(f"Item {i+1} Link: {msg}")
                    else:
                        errors.append(f"Item {i+1}: Link is required")
                    
                    # Validate amount
                    if 'amount' in item:
                        valid, msg = InputValidator.validate_amount(item['amount'])
                        if not valid:
                            errors.append(f"Item {i+1} Amount: {msg}")
                    else:
                        errors.append(f"Item {i+1}: Amount is required")
                    
                    # Validate min fee
                    if 'min_fee' in item:
                        valid, msg = InputValidator.validate_min_fee(item['min_fee'])
                        if not valid:
                            errors.append(f"Item {i+1} Min Fee: {msg}")
                    else:
                        errors.append(f"Item {i+1}: Minimum Fee is required")
        else:
            errors.append("Items list is required")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def check_duplicate_items(items: List[Dict]) -> List[str]:
        """Check for duplicate item links within an order"""
        seen_links = set()
        duplicates = []
        
        for i, item in enumerate(items):
            if 'link' in item:
                link = item['link'].strip().lower()
                if link in seen_links:
                    duplicates.append(f"Item {i+1} is a duplicate")
                else:
                    seen_links.add(link)
        
        return duplicates
    
    @staticmethod
    def validate_stock_availability(items: List[Dict], current_stock: int) -> Tuple[bool, List[str]]:
        """Validate if stock is sufficient for all items"""
        warnings = []
        total_min_fee = sum(item.get('min_fee', 0) for item in items)
        
        if current_stock < total_min_fee:
            warnings.append(f"Current stock ({current_stock}) may not be sufficient for total minimum fee ({total_min_fee})")
        
        for i, item in enumerate(items):
            min_fee = item.get('min_fee', 0)
            if current_stock < min_fee:
                warnings.append(f"Item {i+1}: Current stock insufficient for minimum fee ({min_fee})")
        
        return len(warnings) == 0, warnings