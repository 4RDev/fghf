"""
Local file-based data storage handler for safe data storage and retrieval
"""
import json
import os
import threading
import shutil
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from pathlib import Path
from utils.logger import Logger

class DatabaseManager:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # File paths
        self.orders_file = self.data_dir / "orders.json"
        self.logs_file = self.data_dir / "logs.json"
        self.settings_file = self.data_dir / "settings.json"
        
        self.logger = Logger("FileManager")
        self.lock = threading.Lock()  # Thread safety
        
        # Initialize data files
        self.init_data_files()
    
    def init_data_files(self):
        """Initialize data files with empty structures"""
        try:
            # Initialize orders file
            if not self.orders_file.exists():
                self._write_json(self.orders_file, {"orders": [], "next_id": 1})
            
            # Initialize logs file
            if not self.logs_file.exists():
                self._write_json(self.logs_file, {"logs": []})
            
            # Initialize settings file
            if not self.settings_file.exists():
                self._write_json(self.settings_file, {"settings": {}})
            
            self.logger.success("Data files initialized successfully")
                
        except Exception as e:
            self.logger.error(f"Failed to initialize data files: {str(e)}")
            raise
    
    def _read_json(self, file_path: Path) -> Dict[str, Any]:
        """Safely read JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _write_json(self, file_path: Path, data: Dict[str, Any]):
        """Safely write JSON file"""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    
    def backup_database(self) -> str:
        """Create data backup"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_dir = Path("backups")
            backup_dir.mkdir(exist_ok=True)
            
            backup_path = backup_dir / f"backup_{timestamp}"
            backup_path.mkdir(exist_ok=True)
            
            # Copy all data files
            for file_path in [self.orders_file, self.logs_file, self.settings_file]:
                if file_path.exists():
                    shutil.copy2(file_path, backup_path / file_path.name)
            
            self.logger.success(f"Data backed up to: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            self.logger.error(f"Failed to backup data: {str(e)}")
            return ""
    
    def save_order(self, order_data: Dict[str, Any]) -> int:
        """Save order to file"""
        try:
            with self.lock:
                data = self._read_json(self.orders_file)
                if "orders" not in data:
                    data["orders"] = []
                if "next_id" not in data:
                    data["next_id"] = 1
                
                # Create order with ID
                order_id = data["next_id"]
                data["next_id"] += 1
                
                order = {
                    'id': order_id,
                    'username': order_data['username'],
                    'session_key': order_data['session_key'],
                    'robux_key': order_data['robux_key'],
                    'priority': order_data.get('priority', 1),
                    'status': order_data.get('status', 'waiting'),
                    'sent_count': order_data.get('sent_count', 0),
                    'created_at': datetime.now().isoformat(),
                    'updated_at': datetime.now().isoformat(),
                    'items': []
                }
                
                # Add items with IDs
                item_id = 1
                for item in order_data.get('items', []):
                    order['items'].append({
                        'id': item_id,
                        'link': item['link'],
                        'amount': item['amount'],
                        'min_fee': item['min_fee'],
                        'resend_count': item.get('resend_count', 1),
                        'status': item.get('status', 'pending'),
                        'sent_amount': item.get('sent_amount', 0)
                    })
                    item_id += 1
                
                data["orders"].append(order)
                self._write_json(self.orders_file, data)
                
                self.logger.success(f"Order saved with ID: {order_id}")
                return order_id
                
        except Exception as e:
            self.logger.error(f"Failed to save order: {str(e)}")
            return -1
    
    def get_all_orders(self) -> List[Dict[str, Any]]:
        """Get all orders with their items"""
        try:
            with self.lock:
                data = self._read_json(self.orders_file)
                orders = data.get("orders", [])
                
                # Sort by priority (lower number = higher priority)
                orders.sort(key=lambda x: x.get('priority', 999))
                
                return orders
                
        except Exception as e:
            self.logger.error(f"Failed to get orders: {str(e)}")
            return []
    
    def update_order_status(self, order_id: int, status: str) -> bool:
        """Update order status"""
        try:
            with self.lock:
                data = self._read_json(self.orders_file)
                orders = data.get("orders", [])
                
                for order in orders:
                    if order['id'] == order_id:
                        order['status'] = status
                        order['updated_at'] = datetime.now().isoformat()
                        self._write_json(self.orders_file, data)
                        return True
                
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to update order status: {str(e)}")
            return False
    
    def update_item_status(self, item_id: int, status: str, sent_amount: int = 0) -> bool:
        """Update item status and sent amount"""
        try:
            with self.lock:
                data = self._read_json(self.orders_file)
                orders = data.get("orders", [])
                
                for order in orders:
                    for item in order.get('items', []):
                        if item['id'] == item_id:
                            item['status'] = status
                            item['sent_amount'] = sent_amount
                            order['updated_at'] = datetime.now().isoformat()
                            self._write_json(self.orders_file, data)
                            return True
                
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to update item status: {str(e)}")
            return False
    
    def delete_order(self, order_id: int) -> bool:
        """Delete order and its items"""
        try:
            with self.lock:
                data = self._read_json(self.orders_file)
                orders = data.get("orders", [])
                
                # Filter out the order to delete
                original_count = len(orders)
                data["orders"] = [order for order in orders if order['id'] != order_id]
                
                if len(data["orders"]) < original_count:
                    self._write_json(self.orders_file, data)
                    return True
                
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to delete order: {str(e)}")
            return False
    
    def duplicate_order(self, order_id: int) -> int:
        """Duplicate an existing order"""
        try:
            orders = self.get_all_orders()
            original_order = next((o for o in orders if o['id'] == order_id), None)
            
            if not original_order:
                return -1
            
            # Create new order data
            new_order = {
                'username': original_order['username'],
                'session_key': original_order['session_key'],
                'robux_key': original_order['robux_key'],
                'priority': max([o['priority'] for o in orders] + [0]) + 1,
                'status': 'waiting',
                'sent_count': 0,
                'items': []
            }
            
            # Copy items
            for item in original_order.get('items', []):
                new_order['items'].append({
                    'link': item['link'],
                    'amount': item['amount'],
                    'min_fee': item['min_fee'],
                    'resend_count': item['resend_count'],
                    'status': 'pending',
                    'sent_amount': 0
                })
            
            return self.save_order(new_order)
            
        except Exception as e:
            self.logger.error(f"Failed to duplicate order: {str(e)}")
            return -1
    
    def save_log(self, level: str, message: str, component: str = "") -> bool:
        """Save log entry to file"""
        try:
            with self.lock:
                data = self._read_json(self.logs_file)
                if "logs" not in data:
                    data["logs"] = []
                
                log_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'level': level,
                    'message': message,
                    'component': component
                }
                
                data["logs"].append(log_entry)
                
                # Keep only last 10000 logs to prevent file from growing too large
                if len(data["logs"]) > 10000:
                    data["logs"] = data["logs"][-10000:]
                
                self._write_json(self.logs_file, data)
                return True
                
        except Exception as e:
            print(f"Failed to save log: {str(e)}")  # Don't use logger here to avoid recursion
            return False
    
    def get_logs(self, limit: int = 1000, level_filter: str = None) -> List[Dict[str, Any]]:
        """Get logs from file"""
        try:
            with self.lock:
                data = self._read_json(self.logs_file)
                logs = data.get("logs", [])
                
                # Filter by level if specified
                if level_filter:
                    logs = [log for log in logs if log.get('level') == level_filter]
                
                # Sort by timestamp (newest first) and limit
                logs.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
                return logs[:limit]
                
        except Exception as e:
            print(f"Failed to get logs: {str(e)}")
            return []
    
    def clear_logs(self) -> bool:
        """Clear all logs from file"""
        try:
            with self.lock:
                data = {"logs": []}
                self._write_json(self.logs_file, data)
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to clear logs: {str(e)}")
            return False
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """Get setting value"""
        try:
            with self.lock:
                data = self._read_json(self.settings_file)
                settings = data.get("settings", {})
                return settings.get(key, default)
                
        except Exception as e:
            self.logger.error(f"Failed to get setting {key}: {str(e)}")
            return default
    
    def set_setting(self, key: str, value: Any) -> bool:
        """Set setting value"""
        try:
            with self.lock:
                data = self._read_json(self.settings_file)
                if "settings" not in data:
                    data["settings"] = {}
                
                data["settings"][key] = value
                data["settings"]["updated_at"] = datetime.now().isoformat()
                
                self._write_json(self.settings_file, data)
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to set setting {key}: {str(e)}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            orders = self.get_all_orders()
            logs_data = self._read_json(self.logs_file)
            
            total_items = sum(len(order.get('items', [])) for order in orders)
            
            stats = {
                'total_orders': len(orders),
                'total_items': total_items,
                'total_logs': len(logs_data.get('logs', [])),
                'orders_by_status': {},
                'items_by_status': {}
            }
            
            # Count orders by status
            for order in orders:
                status = order.get('status', 'unknown')
                stats['orders_by_status'][status] = stats['orders_by_status'].get(status, 0) + 1
            
            # Count items by status
            for order in orders:
                for item in order.get('items', []):
                    status = item.get('status', 'unknown')
                    stats['items_by_status'][status] = stats['items_by_status'].get(status, 0) + 1
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get stats: {str(e)}")
            return {}
    
    def cleanup_old_logs(self, days: int = 30) -> int:
        """Remove logs older than specified days"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            with self.lock:
                data = self._read_json(self.logs_file)
                logs = data.get("logs", [])
                
                original_count = len(logs)
                
                # Filter logs newer than cutoff date
                filtered_logs = []
                for log in logs:
                    try:
                        log_date = datetime.fromisoformat(log['timestamp'])
                        if log_date > cutoff_date:
                            filtered_logs.append(log)
                    except (ValueError, KeyError):
                        # Keep logs with invalid timestamps
                        filtered_logs.append(log)
                
                data["logs"] = filtered_logs
                self._write_json(self.logs_file, data)
                
                removed_count = original_count - len(filtered_logs)
                self.logger.info(f"Cleaned up {removed_count} old log entries")
                
                return removed_count
                
        except Exception as e:
            self.logger.error(f"Failed to cleanup old logs: {str(e)}")
            return 0