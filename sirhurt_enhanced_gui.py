# ==============================================
# ENHANCED GUI COMPONENTS - MODERN SCROLLABLE INTERFACE
# ==============================================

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

class ModernScrollableFrame(ctk.CTkScrollableFrame):
    """Enhanced scrollable frame with better performance"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.configure(corner_radius=10)
        
    def clear_all(self):
        """Clear all child widgets"""
        for widget in self.winfo_children():
            widget.destroy()

class EnhancedConsole(ctk.CTkScrollableFrame):
    """Enhanced console with color coding and filtering"""
    
    def __init__(self, parent):
        super().__init__(parent, corner_radius=10)
        
        self.logs = []
        self.filtered_logs = []
        self.current_filter = "all"
        self.max_logs = 1000
        
        # Filter frame
        self.filter_frame = ctk.CTkFrame(self, height=40)
        self.filter_frame.pack(fill="x", padx=5, pady=5)
        self.filter_frame.pack_propagate(False)
        
        # Filter buttons
        self.filter_all_btn = ctk.CTkButton(self.filter_frame, text="All", width=60, height=25,
                                          command=lambda: self.set_filter("all"))
        self.filter_all_btn.pack(side="left", padx=2)
        
        self.filter_success_btn = ctk.CTkButton(self.filter_frame, text="Success", width=60, height=25,
                                              fg_color="#2ecc71", hover_color="#27ae60",
                                              command=lambda: self.set_filter("SUCCESS"))
        self.filter_success_btn.pack(side="left", padx=2)
        
        self.filter_error_btn = ctk.CTkButton(self.filter_frame, text="Error", width=60, height=25,
                                            fg_color="#e74c3c", hover_color="#c0392b",
                                            command=lambda: self.set_filter("ERROR"))
        self.filter_error_btn.pack(side="left", padx=2)
        
        self.filter_warning_btn = ctk.CTkButton(self.filter_frame, text="Warning", width=60, height=25,
                                              fg_color="#f39c12", hover_color="#e67e22",
                                              command=lambda: self.set_filter("WARNING"))
        self.filter_warning_btn.pack(side="left", padx=2)
        
        self.filter_info_btn = ctk.CTkButton(self.filter_frame, text="Info", width=60, height=25,
                                           fg_color="#3498db", hover_color="#2980b9",
                                           command=lambda: self.set_filter("INFO"))
        self.filter_info_btn.pack(side="left", padx=2)
        
        # Clear button
        self.clear_btn = ctk.CTkButton(self.filter_frame, text="Clear", width=60, height=25,
                                     fg_color="#95a5a6", hover_color="#7f8c8d",
                                     command=self.clear_console)
        self.clear_btn.pack(side="right", padx=2)
        
        # Log display area
        self.log_display = ctk.CTkTextbox(self, height=400)
        self.log_display.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Configure text tags for colors
        self.log_display._textbox.tag_config("SUCCESS", foreground="#2ecc71")
        self.log_display._textbox.tag_config("ERROR", foreground="#e74c3c")
        self.log_display._textbox.tag_config("WARNING", foreground="#f39c12")
        self.log_display._textbox.tag_config("INFO", foreground="#3498db")
        self.log_display._textbox.tag_config("DEBUG", foreground="#9b59b6")
        
    def add_log(self, level: str, message: str, source: str = "System"):
        """Add log entry with color coding"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = {
            'timestamp': timestamp,
            'level': level,
            'message': message,
            'source': source
        }
        
        self.logs.append(log_entry)
        
        # Keep only recent logs
        if len(self.logs) > self.max_logs:
            self.logs = self.logs[-self.max_logs:]
        
        # Update display if this log matches current filter
        if self.current_filter == "all" or level == self.current_filter:
            self._add_log_to_display(log_entry)
    
    def _add_log_to_display(self, log_entry: Dict):
        """Add log entry to display with formatting"""
        formatted_text = f"[{log_entry['timestamp']}] {log_entry['level']} ({log_entry['source']}): {log_entry['message']}\n"
        
        self.log_display.configure(state="normal")
        self.log_display.insert("end", formatted_text, log_entry['level'])
        self.log_display.configure(state="disabled")
        self.log_display.see("end")
    
    def set_filter(self, filter_level: str):
        """Set log filter"""
        self.current_filter = filter_level
        self._refresh_display()
    
    def _refresh_display(self):
        """Refresh display with current filter"""
        self.log_display.configure(state="normal")
        self.log_display.delete("1.0", "end")
        
        for log_entry in self.logs:
            if self.current_filter == "all" or log_entry['level'] == self.current_filter:
                self._add_log_to_display(log_entry)
        
        self.log_display.configure(state="disabled")
        self.log_display.see("end")
    
    def clear_console(self):
        """Clear console display (but keep logs in database)"""
        self.log_display.configure(state="normal")
        self.log_display.delete("1.0", "end")
        self.log_display.configure(state="disabled")

class StatusCard(ctk.CTkFrame):
    """Status card component with icon and value"""
    
    def __init__(self, parent, title: str, initial_value: str = "0", icon: str = "📊"):
        super().__init__(parent, corner_radius=10)
        
        self.configure(height=80)
        self.pack_propagate(False)
        
        # Icon
        self.icon_label = ctk.CTkLabel(self, text=icon, font=ctk.CTkFont(size=24))
        self.icon_label.pack(side="left", padx=15, pady=20)
        
        # Content frame
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(side="left", fill="both", expand=True, padx=(0, 15), pady=10)
        
        # Title
        self.title_label = ctk.CTkLabel(content_frame, text=title, 
                                       font=ctk.CTkFont(size=12, weight="bold"))
        self.title_label.pack(anchor="w")
        
        # Value
        self.value_label = ctk.CTkLabel(content_frame, text=initial_value,
                                       font=ctk.CTkFont(size=18, weight="bold"))
        self.value_label.pack(anchor="w")
    
    def update_value(self, value: str, color: str = None):
        """Update card value"""
        self.value_label.configure(text=value)
        if color:
            self.value_label.configure(text_color=color)

class OrderTreeView(ctk.CTkScrollableFrame):
    """Enhanced order tree view with better selection"""
    
    def __init__(self, parent):
        super().__init__(parent, corner_radius=10)
        
        self.orders = []
        self.selected_order = None
        self.selection_callback = None
        
        # Header
        self.header_frame = ctk.CTkFrame(self, height=40)
        self.header_frame.pack(fill="x", padx=5, pady=(5, 0))
        self.header_frame.pack_propagate(False)
        
        headers = ["Priority", "Username", "Items", "Status", "Progress", "Required Robux"]
        widths = [60, 120, 60, 80, 100, 120]
        
        for i, (header, width) in enumerate(zip(headers, widths)):
            label = ctk.CTkLabel(self.header_frame, text=header, 
                               font=ctk.CTkFont(size=12, weight="bold"))
            label.place(x=10 + sum(widths[:i]), y=10)
        
        # Items container
        self.items_frame = ctk.CTkFrame(self)
        self.items_frame.pack(fill="both", expand=True, padx=5, pady=5)
    
    def add_order(self, order_data: Dict):
        """Add order to tree view"""
        # Remove existing entry if any
        order_id = order_data.get('id', '')
        self.remove_order(order_id)
        
        # Create order frame
        order_frame = ctk.CTkFrame(self.items_frame, height=35)
        order_frame.pack(fill="x", padx=2, pady=1)
        order_frame.pack_propagate(False)
        
        # Bind click event
        def on_click(event=None):
            self.select_order(order_data, order_frame)
        
        order_frame.bind("<Button-1>", on_click)
        
        # Order data
        items_count = len(order_data.get('items', []))
        completed_items = order_data.get('sent_count', 0)
        progress = f"{completed_items}/{items_count}"
        
        # Status color mapping
        status_colors = {
            "waiting": "#95a5a6",
            "eligible": "#3498db", 
            "processing": "#f39c12",
            "success": "#2ecc71",
            "partial": "#e67e22",
            "error": "#e74c3c"
        }
        
        status = order_data.get('status', 'waiting')
        status_color = status_colors.get(status, "#95a5a6")
        
        # Create labels
        values = [
            str(order_data.get('priority', 1)),
            order_data.get('username', 'Unknown'),
            str(items_count),
            status.title(),
            progress,
            f"{order_data.get('total_required_robux', 0):,}"
        ]
        
        widths = [60, 120, 60, 80, 100, 120]
        
        for i, (value, width) in enumerate(zip(values, widths)):
            label = ctk.CTkLabel(order_frame, text=value, font=ctk.CTkFont(size=11))
            if i == 3:  # Status column
                label.configure(text_color=status_color)
            label.place(x=10 + sum(widths[:i]), y=7)
            label.bind("<Button-1>", on_click)
        
        # Store order reference
        order_frame.order_data = order_data
        self.orders.append(order_frame)
    
    def remove_order(self, order_id: str):
        """Remove order from tree view"""
        for order_frame in self.orders[:]:
            if hasattr(order_frame, 'order_data') and order_frame.order_data.get('id') == order_id:
                order_frame.destroy()
                self.orders.remove(order_frame)
                break
    
    def select_order(self, order_data: Dict, order_frame):
        """Select order"""
        # Deselect previous
        if self.selected_order:
            for frame in self.orders:
                if hasattr(frame, 'order_data') and frame.order_data.get('id') == self.selected_order.get('id'):
                    frame.configure(fg_color=("gray75", "gray25"))
                    break
        
        # Select new
        order_frame.configure(fg_color=("#3498db", "#2980b9"))
        self.selected_order = order_data
        
        if self.selection_callback:
            self.selection_callback(order_data)
    
    def set_selection_callback(self, callback):
        """Set selection callback"""
        self.selection_callback = callback
    
    def clear_orders(self):
        """Clear all orders"""
        for order_frame in self.orders:
            order_frame.destroy()
        self.orders.clear()
        self.selected_order = None
    
    def get_selected_order(self) -> Optional[Dict]:
        """Get currently selected order"""
        return self.selected_order