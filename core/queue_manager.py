"""
Advanced queue management with priority, retry logic, and state management
"""
import threading
import time
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
from dataclasses import dataclass
from datetime import datetime, timedelta
from core.database import DatabaseManager
from core.browser_handler import BrowserHandler
from utils.logger import Logger

class OrderStatus(Enum):
    WAITING = "waiting"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"

class ItemStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    RETRY = "retry"

@dataclass
class RetryConfig:
    max_attempts: int = 3
    base_delay: float = 60.0  # Base delay in seconds
    backoff_multiplier: float = 2.0
    max_delay: float = 300.0  # Max delay in seconds

class QueueManager:
    """Advanced queue manager with priority, retry, and recovery"""
    
    def __init__(self, db_manager: DatabaseManager, browser_handler: BrowserHandler, 
                 config: Dict[str, Any]):
        self.db_manager = db_manager
        self.browser_handler = browser_handler
        self.config = config
        self.logger = Logger("QueueManager")
        
        # Queue state
        self.is_processing = False
        self.is_paused = False
        self.current_order = None
        self.current_item = None
        
        # Processing settings
        self.item_delay = config.get('processing', {}).get('default_delay', 60)
        self.retry_config = RetryConfig(
            max_attempts=config.get('processing', {}).get('max_retries', 3),
            base_delay=self.item_delay,
            backoff_multiplier=config.get('processing', {}).get('retry_backoff', 2.0)
        )
        
        # Callbacks
        self.on_order_start = None
        self.on_order_complete = None
        self.on_item_start = None
        self.on_item_complete = None
        self.on_status_change = None
        
        # Processing thread
        self.processing_thread = None
        self.stop_event = threading.Event()
        
        # Statistics
        self.stats = {
            'total_processed': 0,
            'successful_items': 0,
            'failed_items': 0,
            'total_robux_sent': 0,
            'session_start_time': None
        }
    
    def set_callbacks(self, **callbacks):
        """Set callback functions"""
        self.on_order_start = callbacks.get('on_order_start')
        self.on_order_complete = callbacks.get('on_order_complete')
        self.on_item_start = callbacks.get('on_item_start')
        self.on_item_complete = callbacks.get('on_item_complete')
        self.on_status_change = callbacks.get('on_status_change')
    
    def start_processing(self, current_stock: int = 0) -> bool:
        """Start queue processing"""
        if self.is_processing:
            self.logger.warning("Queue processing is already running")
            return False
        
        if not self.browser_handler.is_initialized:
            self.logger.error("Browser not initialized")
            return False
        
        self.is_processing = True
        self.is_paused = False
        self.stop_event.clear()
        self.stats['session_start_time'] = datetime.now()
        
        # Start processing thread
        self.processing_thread = threading.Thread(target=self._processing_loop, 
                                                args=(current_stock,), daemon=True)
        self.processing_thread.start()
        
        self.logger.success("Queue processing started")
        self._notify_status_change("processing_started")
        
        return True
    
    def stop_processing(self):
        """Stop queue processing"""
        if not self.is_processing:
            return
        
        self.is_processing = False
        self.stop_event.set()
        
        if self.processing_thread and self.processing_thread.is_alive():
            self.processing_thread.join(timeout=5.0)
        
        self.logger.info("Queue processing stopped")
        self._notify_status_change("processing_stopped")
    
    def pause_processing(self):
        """Pause queue processing"""
        if not self.is_processing:
            return
        
        self.is_paused = True
        self.logger.info("Queue processing paused")
        self._notify_status_change("processing_paused")
    
    def resume_processing(self):
        """Resume queue processing"""
        if not self.is_processing or not self.is_paused:
            return
        
        self.is_paused = False
        self.logger.info("Queue processing resumed")
        self._notify_status_change("processing_resumed")
    
    def _processing_loop(self, current_stock: int):
        """Main processing loop"""
        self.logger.info("Processing loop started")
        
        while self.is_processing and not self.stop_event.is_set():
            try:
                # Check if paused
                if self.is_paused:
                    time.sleep(1)
                    continue
                
                # Get next order to process
                order = self._get_next_order(current_stock)
                
                if not order:
                    # No eligible orders, wait and check again
                    time.sleep(5)
                    continue
                
                # Process order
                self._process_order(order, current_stock)
                
                # Wait between orders
                if self.is_processing and not self.stop_event.is_set():
                    time.sleep(2)  # Brief pause between orders
                
            except Exception as e:
                self.logger.error(f"Error in processing loop: {str(e)}")
                time.sleep(5)  # Wait before continuing
        
        self.logger.info("Processing loop ended")
    
    def _get_next_order(self, current_stock: int) -> Optional[Dict[str, Any]]:
        """Get next eligible order to process"""
        try:
            orders = self.db_manager.get_all_orders()
            
            # Filter eligible orders
            eligible_orders = []
            for order in orders:
                if order['status'] != OrderStatus.WAITING.value:
                    continue
                
                # Check if any items are eligible
                eligible_items = self._get_eligible_items(order['items'], current_stock)
                if eligible_items:
                    order['eligible_items'] = eligible_items
                    eligible_orders.append(order)
            
            if not eligible_orders:
                return None
            
            # Sort by priority (lower number = higher priority)
            eligible_orders.sort(key=lambda x: x['priority'])
            
            return eligible_orders[0]
        
        except Exception as e:
            self.logger.error(f"Error getting next order: {str(e)}")
            return None
    
    def _get_eligible_items(self, items: List[Dict], current_stock: int) -> List[Dict]:
        """Get items that are eligible for processing"""
        eligible = []
        
        for item in items:
            if item['status'] not in [ItemStatus.PENDING.value, ItemStatus.RETRY.value]:
                continue
            
            if current_stock >= item['min_fee']:
                eligible.append(item)
        
        return eligible
    
    def _process_order(self, order: Dict[str, Any], current_stock: int):
        """Process a single order"""
        order_id = order['id']
        self.current_order = order
        
        try:
            # Update order status
            self.db_manager.update_order_status(order_id, OrderStatus.PROCESSING.value)
            
            self.logger.info(f"Processing order for {order['username']} (ID: {order_id})")
            
            if self.on_order_start:
                self.on_order_start(order)
            
            # Process eligible items
            items_processed = 0
            items_successful = 0
            
            for item in order.get('eligible_items', []):
                if not self.is_processing or self.stop_event.is_set():
                    break
                
                if self.is_paused:
                    # Wait for resume
                    while self.is_paused and self.is_processing:
                        time.sleep(1)
                
                success = self._process_item(order, item, current_stock)
                items_processed += 1
                
                if success:
                    items_successful += 1
                
                # Wait between items
                if items_processed < len(order.get('eligible_items', [])):
                    self._wait_with_interruption(self.item_delay)
            
            # Update order status based on results
            if items_successful == len(order.get('eligible_items', [])):
                final_status = OrderStatus.SUCCESS.value
            elif items_successful > 0:
                final_status = OrderStatus.PROCESSING.value  # Partial success
            else:
                final_status = OrderStatus.FAILED.value
            
            self.db_manager.update_order_status(order_id, final_status)
            
            self.logger.success(f"Order processing complete: {items_successful}/{items_processed} items successful")
            
            if self.on_order_complete:
                self.on_order_complete(order, items_successful, items_processed)
        
        except Exception as e:
            self.logger.error(f"Error processing order {order_id}: {str(e)}")
            self.db_manager.update_order_status(order_id, OrderStatus.FAILED.value)
        
        finally:
            self.current_order = None
    
    def _process_item(self, order: Dict[str, Any], item: Dict[str, Any], current_stock: int) -> bool:
        """Process a single item"""
        item_id = item['id']
        self.current_item = item
        
        try:
            self.logger.info(f"Processing item: {item['link']} (Amount: {item['amount']})")
            
            # Update item status
            self.db_manager.update_item_status(item_id, ItemStatus.PROCESSING.value)
            
            if self.on_item_start:
                self.on_item_start(order, item)
            
            # Submit order via browser
            result = self.browser_handler.submit_order(order, item)
            
            if result['success']:
                sent_amount = result.get('sent_amount', 0)
                
                # Update item with success
                if sent_amount >= item['amount']:
                    status = ItemStatus.SUCCESS.value
                else:
                    status = ItemStatus.PARTIAL.value
                
                self.db_manager.update_item_status(item_id, status, sent_amount)
                
                # Update statistics
                self.stats['successful_items'] += 1
                self.stats['total_robux_sent'] += sent_amount
                
                self.logger.success(f"Item processed successfully: {sent_amount} robux sent")
                
                if self.on_item_complete:
                    self.on_item_complete(order, item, True, result)
                
                return True
            
            else:
                # Handle failure
                error_type = result.get('error_type', 'unknown')
                error_message = result.get('message', 'Unknown error')
                
                self.logger.error(f"Item processing failed: {error_message}")
                
                # Determine if retry is appropriate
                should_retry = self._should_retry_item(item, error_type)
                
                if should_retry:
                    self.db_manager.update_item_status(item_id, ItemStatus.RETRY.value)
                    self.logger.info(f"Item scheduled for retry: {item['link']}")
                else:
                    self.db_manager.update_item_status(item_id, ItemStatus.FAILED.value)
                    self.stats['failed_items'] += 1
                
                if self.on_item_complete:
                    self.on_item_complete(order, item, False, result)
                
                return False
        
        except Exception as e:
            self.logger.error(f"Error processing item {item_id}: {str(e)}")
            self.db_manager.update_item_status(item_id, ItemStatus.FAILED.value)
            self.stats['failed_items'] += 1
            
            if self.on_item_complete:
                self.on_item_complete(order, item, False, {'error': str(e)})
            
            return False
        
        finally:
            self.current_item = None
    
    def _should_retry_item(self, item: Dict[str, Any], error_type: str) -> bool:
        """Determine if an item should be retried"""
        # Get retry count from item or default to 0
        retry_count = item.get('retry_count', 0)
        
        if retry_count >= self.retry_config.max_attempts:
            return False
        
        # Don't retry certain error types
        no_retry_errors = ['invalid_user', 'invalid_item', 'captcha_required']
        if error_type in no_retry_errors:
            return False
        
        return True
    
    def _wait_with_interruption(self, delay_seconds: float):
        """Wait for specified time while checking for interruption"""
        end_time = time.time() + delay_seconds
        
        while time.time() < end_time and self.is_processing and not self.stop_event.is_set():
            if self.is_paused:
                # Pause the countdown
                while self.is_paused and self.is_processing:
                    time.sleep(0.5)
                # Recalculate end time after resume
                end_time = time.time() + (end_time - time.time())
            
            time.sleep(0.5)
    
    def _notify_status_change(self, status: str):
        """Notify listeners about status change"""
        if self.on_status_change:
            try:
                self.on_status_change(status, self.get_status())
            except Exception as e:
                self.logger.error(f"Error in status change callback: {str(e)}")
    
    def get_queue_summary(self) -> Dict[str, Any]:
        """Get queue summary information"""
        try:
            orders = self.db_manager.get_all_orders()
            
            summary = {
                'total_orders': len(orders),
                'waiting_orders': 0,
                'processing_orders': 0,
                'completed_orders': 0,
                'failed_orders': 0,
                'total_items': 0,
                'pending_items': 0,
                'successful_items': 0,
                'failed_items': 0
            }
            
            for order in orders:
                summary['total_items'] += len(order.get('items', []))
                
                status = order['status']
                if status == OrderStatus.WAITING.value:
                    summary['waiting_orders'] += 1
                elif status == OrderStatus.PROCESSING.value:
                    summary['processing_orders'] += 1
                elif status == OrderStatus.SUCCESS.value:
                    summary['completed_orders'] += 1
                elif status == OrderStatus.FAILED.value:
                    summary['failed_orders'] += 1
                
                for item in order.get('items', []):
                    item_status = item['status']
                    if item_status in [ItemStatus.PENDING.value, ItemStatus.RETRY.value]:
                        summary['pending_items'] += 1
                    elif item_status in [ItemStatus.SUCCESS.value, ItemStatus.PARTIAL.value]:
                        summary['successful_items'] += 1
                    elif item_status == ItemStatus.FAILED.value:
                        summary['failed_items'] += 1
            
            return summary
        
        except Exception as e:
            self.logger.error(f"Error getting queue summary: {str(e)}")
            return {}
    
    def get_status(self) -> Dict[str, Any]:
        """Get detailed queue manager status"""
        return {
            'is_processing': self.is_processing,
            'is_paused': self.is_paused,
            'current_order': self.current_order['username'] if self.current_order else None,
            'current_item': self.current_item['link'][:50] + "..." if self.current_item and len(self.current_item['link']) > 50 else self.current_item['link'] if self.current_item else None,
            'stats': self.stats.copy(),
            'session_duration': str(datetime.now() - self.stats['session_start_time']) if self.stats['session_start_time'] else "Not started"
        }
    
    def update_item_delay(self, delay_seconds: float):
        """Update delay between items"""
        self.item_delay = delay_seconds
        self.logger.info(f"Item delay updated to {delay_seconds} seconds")
    
    def retry_failed_items(self) -> int:
        """Reset failed items to retry status"""
        try:
            orders = self.db_manager.get_all_orders()
            retry_count = 0
            
            for order in orders:
                for item in order.get('items', []):
                    if item['status'] == ItemStatus.FAILED.value:
                        self.db_manager.update_item_status(item['id'], ItemStatus.RETRY.value)
                        retry_count += 1
            
            self.logger.info(f"Reset {retry_count} failed items to retry status")
            return retry_count
        
        except Exception as e:
            self.logger.error(f"Error retrying failed items: {str(e)}")
            return 0
    
    def clear_completed_orders(self) -> int:
        """Remove completed orders from queue"""
        try:
            orders = self.db_manager.get_all_orders()
            removed_count = 0
            
            for order in orders:
                if order['status'] == OrderStatus.SUCCESS.value:
                    # Check if all items are actually complete
                    all_complete = all(item['status'] in [ItemStatus.SUCCESS.value, ItemStatus.PARTIAL.value] 
                                     for item in order.get('items', []))
                    
                    if all_complete:
                        self.db_manager.delete_order(order['id'])
                        removed_count += 1
            
            self.logger.info(f"Removed {removed_count} completed orders")
            return removed_count
        
        except Exception as e:
            self.logger.error(f"Error clearing completed orders: {str(e)}")
            return 0