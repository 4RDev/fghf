"""
Modern console widget with colors, filters, and search functionality
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import scrolledtext
from typing import Dict, List, Optional, Callable
from datetime import datetime
import threading
import queue
import re

class ModernConsole(ctk.CTkFrame):
    """Advanced console widget with modern styling and features"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        # Console state
        self.max_lines = 1000
        self.log_buffer = queue.Queue()
        self.is_auto_scroll = True
        self.search_pattern = ""
        
        # Color scheme for different log levels
        self.colors = {
            "DEBUG": "#8e44ad",     # Purple
            "INFO": "#3498db",      # Blue  
            "SUCCESS": "#2ecc71",   # Green
            "WARNING": "#f39c12",   # Orange
            "ERROR": "#e74c3c",     # Red
            "CRITICAL": "#c0392b"   # Dark Red
        }
        
        # Filter state
        self.active_filters = set(["DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"])
        
        self._setup_ui()
        self._start_log_processor()
    
    def _setup_ui(self):
        """Setup console UI components"""
        
        # Header with controls
        header_frame = ctk.CTkFrame(self)
        header_frame.pack(fill="x", padx=5, pady=(5, 0))
        
        # Title
        title_label = ctk.CTkLabel(header_frame, text="Console Log", 
                                 font=ctk.CTkFont(size=14, weight="bold"))
        title_label.pack(side="left", padx=10, pady=5)
        
        # Controls frame
        controls_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        controls_frame.pack(side="right", padx=10, pady=5)
        
        # Search entry
        self.search_entry = ctk.CTkEntry(controls_frame, placeholder_text="Search logs...")
        self.search_entry.pack(side="left", padx=(0, 5))
        self.search_entry.bind("<KeyRelease>", self._on_search_change)
        
        # Auto-scroll toggle
        self.auto_scroll_var = ctk.BooleanVar(value=True)
        auto_scroll_checkbox = ctk.CTkCheckBox(controls_frame, text="Auto-scroll", 
                                             variable=self.auto_scroll_var,
                                             command=self._toggle_auto_scroll)
        auto_scroll_checkbox.pack(side="left", padx=5)
        
        # Clear button
        clear_button = ctk.CTkButton(controls_frame, text="Clear", width=60,
                                   command=self.clear_console)
        clear_button.pack(side="left", padx=5)
        
        # Export button
        export_button = ctk.CTkButton(controls_frame, text="Export", width=60,
                                    command=self.export_logs)
        export_button.pack(side="left", padx=5)
        
        # Filter frame
        filter_frame = ctk.CTkFrame(self)
        filter_frame.pack(fill="x", padx=5, pady=2)
        
        filter_label = ctk.CTkLabel(filter_frame, text="Filters:", 
                                  font=ctk.CTkFont(size=12, weight="bold"))
        filter_label.pack(side="left", padx=10, pady=5)
        
        # Filter checkboxes
        self.filter_vars = {}
        for level in ["DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"]:
            var = ctk.BooleanVar(value=True)
            checkbox = ctk.CTkCheckBox(filter_frame, text=level, variable=var,
                                     command=lambda l=level: self._toggle_filter(l))
            checkbox.pack(side="left", padx=5, pady=5)
            self.filter_vars[level] = var
        
        # Console text area
        console_frame = ctk.CTkFrame(self)
        console_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create text widget with scrollbar
        self.text_widget = tk.Text(console_frame, wrap=tk.WORD, 
                                 bg="#212121", fg="#ffffff", 
                                 font=("Consolas", 10),
                                 selectbackground="#1f538d",
                                 insertbackground="#ffffff",
                                 borderwidth=0, highlightthickness=0)
        
        scrollbar = tk.Scrollbar(console_frame, command=self.text_widget.yview)
        self.text_widget.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.text_widget.pack(side="left", fill="both", expand=True)
        
        # Configure text tags for colors
        for level, color in self.colors.items():
            self.text_widget.tag_configure(level, foreground=color)
        
        # Configure search highlight tag
        self.text_widget.tag_configure("SEARCH_HIGHLIGHT", 
                                     background="#f39c12", foreground="#000000")
        
        # Status bar
        status_frame = ctk.CTkFrame(self)
        status_frame.pack(fill="x", padx=5, pady=(0, 5))
        
        self.status_label = ctk.CTkLabel(status_frame, text="Ready", 
                                       font=ctk.CTkFont(size=10))
        self.status_label.pack(side="left", padx=10, pady=2)
        
        self.line_count_label = ctk.CTkLabel(status_frame, text="Lines: 0", 
                                           font=ctk.CTkFont(size=10))
        self.line_count_label.pack(side="right", padx=10, pady=2)
    
    def _start_log_processor(self):
        """Start background thread to process log entries"""
        def process_logs():
            while True:
                try:
                    log_entry = self.log_buffer.get(timeout=0.1)
                    if log_entry is None:  # Shutdown signal
                        break
                    
                    self._add_log_to_display(log_entry)
                    self.log_buffer.task_done()
                    
                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"Error processing log: {e}")
        
        self.log_processor_thread = threading.Thread(target=process_logs, daemon=True)
        self.log_processor_thread.start()
    
    def add_log(self, level: str, message: str, component: str = ""):
        """Add log entry to console (thread-safe)"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = {
            'timestamp': timestamp,
            'level': level.upper(),
            'message': message,
            'component': component
        }
        
        self.log_buffer.put(log_entry)
    
    def _add_log_to_display(self, log_entry: Dict):
        """Add log entry to display (called from UI thread)"""
        level = log_entry['level']
        
        # Check if this log level is filtered
        if level not in self.active_filters:
            return
        
        # Format log line
        timestamp = log_entry['timestamp']
        component = log_entry['component']
        message = log_entry['message']
        
        if component:
            log_line = f"[{timestamp}] {component} - {level}: {message}\n"
        else:
            log_line = f"[{timestamp}] {level}: {message}\n"
        
        # Add to text widget
        self.text_widget.insert(tk.END, log_line, level)
        
        # Highlight search terms
        if self.search_pattern:
            self._highlight_search_terms()
        
        # Manage buffer size
        self._manage_buffer_size()
        
        # Auto-scroll if enabled
        if self.is_auto_scroll:
            self.text_widget.see(tk.END)
        
        # Update status
        self._update_status()
    
    def _manage_buffer_size(self):
        """Keep console buffer within limits"""
        lines = self.text_widget.get("1.0", tk.END).count('\n')
        if lines > self.max_lines:
            # Remove oldest lines
            lines_to_remove = lines - self.max_lines + 100  # Remove extra for performance
            end_line = f"{lines_to_remove}.0"
            self.text_widget.delete("1.0", end_line)
    
    def _highlight_search_terms(self):
        """Highlight search terms in console"""
        if not self.search_pattern:
            return
        
        # Remove existing highlights
        self.text_widget.tag_remove("SEARCH_HIGHLIGHT", "1.0", tk.END)
        
        # Find and highlight matches
        start_pos = "1.0"
        while True:
            pos = self.text_widget.search(self.search_pattern, start_pos, 
                                        stopindex=tk.END, regexp=True)
            if not pos:
                break
            
            end_pos = f"{pos}+{len(self.search_pattern)}c"
            self.text_widget.tag_add("SEARCH_HIGHLIGHT", pos, end_pos)
            start_pos = end_pos
    
    def _on_search_change(self, event=None):
        """Handle search pattern change"""
        pattern = self.search_entry.get()
        self.search_pattern = pattern
        
        if pattern:
            try:
                # Test if pattern is valid regex
                re.compile(pattern)
                self._highlight_search_terms()
                self.status_label.configure(text=f"Searching: {pattern}")
            except re.error:
                self.status_label.configure(text="Invalid search pattern")
        else:
            self.text_widget.tag_remove("SEARCH_HIGHLIGHT", "1.0", tk.END)
            self.status_label.configure(text="Ready")
    
    def _toggle_filter(self, level: str):
        """Toggle log level filter"""
        if self.filter_vars[level].get():
            self.active_filters.add(level)
        else:
            self.active_filters.discard(level)
        
        # Refresh display
        self._refresh_display()
    
    def _toggle_auto_scroll(self):
        """Toggle auto-scroll functionality"""
        self.is_auto_scroll = self.auto_scroll_var.get()
    
    def _refresh_display(self):
        """Refresh console display with current filters"""
        # This is a simplified refresh - in a full implementation,
        # you'd store all logs and re-filter them
        self.status_label.configure(text="Filters updated")
    
    def _update_status(self):
        """Update status information"""
        lines = self.text_widget.get("1.0", tk.END).count('\n')
        self.line_count_label.configure(text=f"Lines: {lines}")
    
    def clear_console(self):
        """Clear console display"""
        from gui.components import ConfirmDialog
        
        if ConfirmDialog.ask_yes_no("Clear Console", "Are you sure you want to clear the console?"):
            self.text_widget.delete("1.0", tk.END)
            self.status_label.configure(text="Console cleared")
            self.line_count_label.configure(text="Lines: 0")
    
    def export_logs(self):
        """Export console logs to file"""
        try:
            from tkinter import filedialog
            
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
                title="Export Console Logs"
            )
            
            if filename:
                content = self.text_widget.get("1.0", tk.END)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                self.status_label.configure(text=f"Logs exported to {filename}")
        
        except Exception as e:
            from gui.components import ConfirmDialog
            ConfirmDialog.show_error("Export Error", f"Failed to export logs: {str(e)}")
    
    def get_logs_text(self) -> str:
        """Get all console text"""
        return self.text_widget.get("1.0", tk.END)
    
    def scroll_to_end(self):
        """Scroll console to end"""
        self.text_widget.see(tk.END)
    
    def scroll_to_start(self):
        """Scroll console to start"""
        self.text_widget.see("1.0")
    
    def find_next(self, pattern: str):
        """Find next occurrence of pattern"""
        try:
            current_pos = self.text_widget.index(tk.INSERT)
            pos = self.text_widget.search(pattern, current_pos, stopindex=tk.END)
            
            if pos:
                self.text_widget.mark_set(tk.INSERT, pos)
                self.text_widget.see(pos)
                end_pos = f"{pos}+{len(pattern)}c"
                self.text_widget.tag_remove("SEARCH_HIGHLIGHT", "1.0", tk.END)
                self.text_widget.tag_add("SEARCH_HIGHLIGHT", pos, end_pos)
                return True
            else:
                return False
        
        except Exception:
            return False
    
    def set_max_lines(self, max_lines: int):
        """Set maximum number of lines to keep in console"""
        self.max_lines = max_lines
    
    def get_stats(self) -> Dict[str, int]:
        """Get console statistics"""
        content = self.text_widget.get("1.0", tk.END)
        lines = content.count('\n')
        
        # Count log levels
        stats = {"total_lines": lines}
        for level in self.colors.keys():
            stats[level.lower()] = content.count(f"] {level}:")
        
        return stats

# Convenience functions for global console
_global_console = None

def set_global_console(console: ModernConsole):
    """Set global console instance"""
    global _global_console
    _global_console = console

def log_debug(message: str, component: str = ""):
    """Log debug message to global console"""
    if _global_console:
        _global_console.add_log("DEBUG", message, component)

def log_info(message: str, component: str = ""):
    """Log info message to global console"""
    if _global_console:
        _global_console.add_log("INFO", message, component)

def log_success(message: str, component: str = ""):
    """Log success message to global console"""
    if _global_console:
        _global_console.add_log("SUCCESS", message, component)

def log_warning(message: str, component: str = ""):
    """Log warning message to global console"""
    if _global_console:
        _global_console.add_log("WARNING", message, component)

def log_error(message: str, component: str = ""):
    """Log error message to global console"""
    if _global_console:
        _global_console.add_log("ERROR", message, component)

def log_critical(message: str, component: str = ""):
    """Log critical message to global console"""
    if _global_console:
        _global_console.add_log("CRITICAL", message, component)