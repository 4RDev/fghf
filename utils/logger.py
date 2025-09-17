"""
Professional logging system with colors and database integration
"""
import logging
import sys
from datetime import datetime
from typing import Optional
from enum import Enum

class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class ColorFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[34m',      # Blue
        'SUCCESS': '\033[32m',   # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m'       # Reset
    }
    
    def format(self, record):
        # Add color based on level
        level_color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset_color = self.COLORS['RESET']
        
        # Format timestamp
        timestamp = datetime.fromtimestamp(record.created).strftime('%H:%M:%S')
        
        # Create colored message
        colored_message = f"{level_color}[{timestamp}] {record.levelname}{reset_color}: {record.getMessage()}"
        
        if record.name != 'root':
            colored_message = f"{level_color}[{timestamp}] {record.name} - {record.levelname}{reset_color}: {record.getMessage()}"
        
        return colored_message

class Logger:
    """Enhanced logger with database integration and colors"""
    
    def __init__(self, name: str = "SirHurt", db_manager=None):
        self.name = name
        self.db_manager = db_manager
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            # Console handler with colors
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.DEBUG)
            console_handler.setFormatter(ColorFormatter())
            
            self.logger.addHandler(console_handler)
        
        # Add SUCCESS level
        logging.addLevelName(25, "SUCCESS")
    
    def set_db_manager(self, db_manager):
        """Set database manager for log persistence"""
        self.db_manager = db_manager
    
    def _log_to_db(self, level: str, message: str):
        """Save log to database if available"""
        if self.db_manager:
            try:
                self.db_manager.save_log(level, message, self.name)
            except Exception:
                pass  # Don't let database errors break logging
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)
        self._log_to_db("DEBUG", message)
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
        self._log_to_db("INFO", message)
    
    def success(self, message: str):
        """Log success message"""
        self.logger.log(25, message)  # SUCCESS level = 25
        self._log_to_db("SUCCESS", message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
        self._log_to_db("WARNING", message)
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
        self._log_to_db("ERROR", message)
    
    def critical(self, message: str):
        """Log critical message"""
        self.logger.critical(message)
        self._log_to_db("CRITICAL", message)

# Global logger instance
main_logger = Logger("SirHurt")