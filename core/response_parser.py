"""
Robust HTML response parser for Sirhurt success/failure detection
"""
import re
from bs4 import BeautifulSoup
from typing import Dict, Optional, Tuple, Any
from utils.logger import Logger

class ResponseParser:
    """Parse HTML responses from Sirhurt to detect success/failure and extract details"""
    
    def __init__(self):
        self.logger = Logger("ResponseParser")
        
        # Success patterns
        self.success_patterns = [
            r'Successfully gave user\s+(\d+)',
            r'Sucessfully gave user\s+(\d+)',  # Note: typo in original
            r'Successfully sent\s+(\d+)',
            r'Sent\s+(\d+)\s+robux',
            r'Transfer complete:\s+(\d+)',
        ]
        
        # Partial success patterns
        self.partial_patterns = [
            r'Successfully gave user\s+(\d+).*?(\d+)\s+remaining',
            r'Sent\s+(\d+).*?(\d+)\s+remaining',
            r'Partial transfer:\s+(\d+)',
        ]
        
        # Error patterns
        self.error_patterns = [
            r'insufficient funds',
            r'user not found',
            r'invalid item',
            r'transaction failed',
            r'error occurred',
            r'unable to process',
            r'captcha required',
            r'rate limited',
        ]
        
        # Balance patterns
        self.balance_patterns = [
            r'You have\s+(\d+)\s+remaining ROBUX',
            r'Balance remaining:\s+(\d+)',
            r'(\d+)\s+robux remaining',
        ]
    
    def parse_response(self, html_content: str, expected_amount: int = 0) -> Dict[str, Any]:
        """
        Parse HTML response and extract transaction details
        
        Returns:
            Dict with keys: success, sent_amount, remaining_amount, message, error_type
        """
        if not html_content:
            return {
                'success': False,
                'sent_amount': 0,
                'remaining_amount': 0,
                'message': 'Empty response received',
                'error_type': 'empty_response',
                'raw_html': ''
            }
        
        try:
            # Clean and parse HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract text content
            text_content = soup.get_text()
            
            # Look for specific elements that might contain the response
            response_elements = []
            
            # Check for common response containers
            for selector in ['label', '.text-center', '.alert', '.message', '.response']:
                elements = soup.select(selector)
                response_elements.extend(elements)
            
            # Extract text from all potential response elements
            all_text = text_content
            for element in response_elements:
                all_text += " " + element.get_text()
            
            self.logger.debug(f"Extracted text for parsing: {all_text[:200]}...")
            
            # Parse the response
            result = self._analyze_response_text(all_text, expected_amount)
            result['raw_html'] = html_content[:1000]  # First 1000 chars for debugging
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error parsing HTML response: {str(e)}")
            return {
                'success': False,
                'sent_amount': 0,
                'remaining_amount': 0,
                'message': f'Parse error: {str(e)}',
                'error_type': 'parse_error',
                'raw_html': html_content[:500]
            }
    
    def _analyze_response_text(self, text: str, expected_amount: int) -> Dict[str, Any]:
        """Analyze extracted text for success/failure patterns"""
        
        text_lower = text.lower()
        
        # Check for success patterns first
        for pattern in self.success_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    sent_amount = int(match.group(1))
                    
                    # Check for remaining balance
                    remaining_amount = self._extract_remaining_balance(text)
                    
                    # Determine if this is full or partial success
                    is_full_success = (expected_amount == 0 or sent_amount >= expected_amount)
                    
                    message = f"Successfully sent {sent_amount} robux"
                    if remaining_amount > 0:
                        message += f" ({remaining_amount} remaining to be paid)"
                    
                    self.logger.success(f"Parsed success: sent={sent_amount}, remaining={remaining_amount}")
                    
                    return {
                        'success': True,
                        'sent_amount': sent_amount,
                        'remaining_amount': remaining_amount,
                        'message': message,
                        'error_type': None,
                        'is_partial': not is_full_success
                    }
                    
                except (ValueError, IndexError) as e:
                    self.logger.warning(f"Failed to extract amount from match: {str(e)}")
                    continue
        
        # Check for partial success patterns
        for pattern in self.partial_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    sent_amount = int(match.group(1))
                    remaining_amount = int(match.group(2)) if len(match.groups()) > 1 else 0
                    
                    message = f"Partial success: sent {sent_amount} robux, {remaining_amount} remaining"
                    
                    self.logger.warning(f"Parsed partial success: sent={sent_amount}, remaining={remaining_amount}")
                    
                    return {
                        'success': True,
                        'sent_amount': sent_amount,
                        'remaining_amount': remaining_amount,
                        'message': message,
                        'error_type': None,
                        'is_partial': True
                    }
                    
                except (ValueError, IndexError) as e:
                    self.logger.warning(f"Failed to extract amounts from partial match: {str(e)}")
                    continue
        
        # Check for error patterns
        error_type = self._detect_error_type(text_lower)
        if error_type:
            message = self._extract_error_message(text)
            
            self.logger.error(f"Detected error: {error_type} - {message}")
            
            return {
                'success': False,
                'sent_amount': 0,
                'remaining_amount': 0,
                'message': message,
                'error_type': error_type,
                'is_partial': False
            }
        
        # No clear success or error pattern found
        self.logger.warning("No clear success/error pattern found in response")
        
        return {
            'success': False,
            'sent_amount': 0,
            'remaining_amount': 0,
            'message': 'Unclear response - please check manually',
            'error_type': 'unclear_response',
            'is_partial': False
        }
    
    def _extract_remaining_balance(self, text: str) -> int:
        """Extract remaining balance from response text"""
        for pattern in self.balance_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    return int(match.group(1))
                except (ValueError, IndexError):
                    continue
        return 0
    
    def _detect_error_type(self, text_lower: str) -> Optional[str]:
        """Detect the type of error from response text"""
        for pattern in self.error_patterns:
            if re.search(pattern, text_lower):
                if 'insufficient' in pattern or 'funds' in pattern:
                    return 'insufficient_funds'
                elif 'user not found' in pattern:
                    return 'invalid_user'
                elif 'invalid item' in pattern:
                    return 'invalid_item'
                elif 'captcha' in pattern:
                    return 'captcha_required'
                elif 'rate limit' in pattern:
                    return 'rate_limited'
                else:
                    return 'transaction_error'
        return None
    
    def _extract_error_message(self, text: str) -> str:
        """Extract detailed error message from response"""
        # Look for common error message containers
        lines = text.split('\n')
        
        # Look for lines that might contain error messages
        error_keywords = ['error', 'failed', 'unable', 'invalid', 'insufficient', 'not found']
        
        for line in lines:
            line_lower = line.strip().lower()
            if any(keyword in line_lower for keyword in error_keywords):
                if len(line.strip()) > 5:  # Avoid very short lines
                    return line.strip()
        
        # Fallback: return first non-empty line
        for line in lines:
            if line.strip() and len(line.strip()) > 10:
                return line.strip()
        
        return "Transaction failed - check response manually"
    
    def validate_response_format(self, html_content: str) -> Tuple[bool, str]:
        """Validate that the response appears to be from Sirhurt"""
        if not html_content:
            return False, "Empty response"
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Look for Sirhurt-specific elements
            sirhurt_indicators = [
                soup.title and 'sirhurt' in soup.title.get_text().lower(),
                soup.find('a', href=lambda x: x and 'sirhurt.net' in x),
                'sirhurt' in html_content.lower(),
                'robux' in html_content.lower(),
            ]
            
            if any(sirhurt_indicators):
                return True, "Valid Sirhurt response"
            else:
                return False, "Response does not appear to be from Sirhurt"
                
        except Exception as e:
            return False, f"Error validating response: {str(e)}"
    
    def extract_debug_info(self, html_content: str) -> Dict[str, Any]:
        """Extract debugging information from response"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            debug_info = {
                'title': soup.title.get_text() if soup.title else 'No title',
                'form_present': bool(soup.find('form')),
                'labels': [label.get_text().strip() for label in soup.find_all('label')],
                'alerts': [alert.get_text().strip() for alert in soup.find_all(class_=re.compile('alert'))],
                'text_centers': [tc.get_text().strip() for tc in soup.find_all(class_='text-center')],
                'content_length': len(html_content),
                'contains_robux': 'robux' in html_content.lower(),
                'contains_success': any(word in html_content.lower() for word in ['success', 'successful', 'gave']),
                'contains_error': any(word in html_content.lower() for word in ['error', 'failed', 'unable']),
            }
            
            return debug_info
            
        except Exception as e:
            return {'error': f"Failed to extract debug info: {str(e)}"}