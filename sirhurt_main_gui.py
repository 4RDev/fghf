#!/usr/bin/env python3
"""
Main GUI Application for SirHurt Enhanced Pro
Complete implementation with proper imports and simplified structure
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

# Import our enhanced components
from sirhurt_enhanced_pro import *
from sirhurt_enhanced_gui import *

# ==============================================
# MAIN APPLICATION CLASS
# ==============================================

class SirHurtEnhancedApp(ctk.CTk):
    """Main SirHurt Enhanced Pro Application with modern GUI"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize data manager first
        self.data_manager = EnhancedDataManager()
        
        # Components (will be initialized in _initialize_components)
        self.token_manager = None
        self.browser_handler = None
        self.discord_monitor = None
        self.queue_manager = None
        
        # Application state
        self.current_stock = 0
        self.is_working = False
        self.selected_order = None
        
        # GUI components
        self.console = None
        self.order_tree = None
        self.status_cards = {}
        
        # Setup GUI
        self._setup_window()
        self._create_gui()
        self._initialize_components()
        self._load_initial_data()
        
        # Start periodic updates
        self._schedule_updates()
    
    def _setup_window(self):
        """Setup main window properties"""
        self.title("SirHurt Enhanced Pro Auto-Buyer v3.0")
        self.geometry("1600x1000")
        self.minsize(1200, 800)
        
        # Set dark theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _create_gui(self):
        """Create main GUI layout"""
        
        # Sidebar
        self._create_sidebar()
        
        # Main content area with tabs
        self._create_main_content()
        
        # Status bar
        self._create_status_bar()
    
    def _create_sidebar(self):
        """Create sidebar with controls and status"""
        
        sidebar_frame = ctk.CTkScrollableFrame(self, width=320, corner_radius=0)
        sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=(20, 10), pady=20)
        
        # App title
        title_label = ctk.CTkLabel(sidebar_frame, text="SirHurt Enhanced Pro", 
                                 font=ctk.CTkFont(size=24, weight="bold"))
        title_label.pack(pady=(20, 10))
        
        version_label = ctk.CTkLabel(sidebar_frame, text="v3.0 Enhanced", 
                                   font=ctk.CTkFont(size=12))
        version_label.pack(pady=(0, 20))
        
        # Discord section
        discord_section = ctk.CTkFrame(sidebar_frame)
        discord_section.pack(fill="x", pady=10)
        
        discord_title = ctk.CTkLabel(discord_section, text="🔗 Discord Monitor", 
                                   font=ctk.CTkFont(size=16, weight="bold"))
        discord_title.pack(pady=(15, 10))
        
        self.status_cards['discord'] = StatusCard(discord_section, "Connection", "Connecting...", "📡")
        self.status_cards['discord'].pack(fill="x", padx=15, pady=5)
        
        self.status_cards['stock'] = StatusCard(discord_section, "Current Stock", "0 ROBUX", "💰")
        self.status_cards['stock'].pack(fill="x", padx=15, pady=(5, 15))
        
        # Token management buttons
        token_frame = ctk.CTkFrame(discord_section, fg_color="transparent")
        token_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        refresh_token_btn = ctk.CTkButton(token_frame, text="🔄 Refresh Token", 
                                        command=self._refresh_token, height=32)
        refresh_token_btn.pack(fill="x", pady=2)
        
        qr_login_btn = ctk.CTkButton(token_frame, text="📱 QR Login", 
                                   command=self._show_qr_login, height=32)
        qr_login_btn.pack(fill="x", pady=2)
        
        # Browser section
        browser_section = ctk.CTkFrame(sidebar_frame)
        browser_section.pack(fill="x", pady=10)
        
        browser_title = ctk.CTkLabel(browser_section, text="🌐 Browser Status", 
                                   font=ctk.CTkFont(size=16, weight="bold"))
        browser_title.pack(pady=(15, 10))
        
        self.status_cards['browser'] = StatusCard(browser_section, "Browser", "Not Initialized", "🔧")
        self.status_cards['browser'].pack(fill="x", padx=15, pady=5)
        
        init_browser_btn = ctk.CTkButton(browser_section, text="🚀 Initialize Browser", 
                                       command=self._initialize_browser, height=32)
        init_browser_btn.pack(fill="x", padx=15, pady=(5, 15))
        
        # Queue control section
        queue_section = ctk.CTkFrame(sidebar_frame)
        queue_section.pack(fill="x", pady=10)
        
        queue_title = ctk.CTkLabel(queue_section, text="⚡ Queue Control", 
                                 font=ctk.CTkFont(size=16, weight="bold"))
        queue_title.pack(pady=(15, 10))
        
        self.status_cards['queue'] = StatusCard(queue_section, "Queue Status", "Stopped", "🎯")
        self.status_cards['queue'].pack(fill="x", padx=15, pady=5)
        
        self.status_cards['current'] = StatusCard(queue_section, "Current Order", "None", "👤")
        self.status_cards['current'].pack(fill="x", padx=15, pady=(5, 10))
        
        # Control buttons
        control_frame = ctk.CTkFrame(queue_section, fg_color="transparent")
        control_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        self.start_btn = ctk.CTkButton(control_frame, text="▶️ Start Working", 
                                     fg_color="#2ecc71", hover_color="#27ae60",
                                     command=self._toggle_working, height=40)
        self.start_btn.pack(fill="x", pady=2)
        
        self.pause_btn = ctk.CTkButton(control_frame, text="⏸️ Pause", 
                                     fg_color="#f39c12", hover_color="#e67e22",
                                     command=self._pause_working, height=32, state="disabled")
        self.pause_btn.pack(fill="x", pady=2)
        
        self.stop_btn = ctk.CTkButton(control_frame, text="⏹️ Stop", 
                                    fg_color="#e74c3c", hover_color="#c0392b",
                                    command=self._stop_working, height=32, state="disabled")
        self.stop_btn.pack(fill="x", pady=2)
        
        # Statistics section
        stats_section = ctk.CTkFrame(sidebar_frame)
        stats_section.pack(fill="x", pady=10)
        
        stats_title = ctk.CTkLabel(stats_section, text="📊 Statistics", 
                                 font=ctk.CTkFont(size=16, weight="bold"))
        stats_title.pack(pady=(15, 10))
        
        self.status_cards['total_orders'] = StatusCard(stats_section, "Total Orders", "0", "📋")
        self.status_cards['total_orders'].pack(fill="x", padx=15, pady=5)
        
        self.status_cards['eligible'] = StatusCard(stats_section, "Eligible Orders", "0", "✅")
        self.status_cards['eligible'].pack(fill="x", padx=15, pady=5)
        
        self.status_cards['completed'] = StatusCard(stats_section, "Completed", "0", "🎉")
        self.status_cards['completed'].pack(fill="x", padx=15, pady=(5, 15))
    
    def _create_main_content(self):
        """Create main content area with tabs"""
        
        # Main tabview
        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.grid(row=0, column=1, sticky="nsew", padx=(0, 20), pady=20)
        
        # Orders tab
        self._create_orders_tab()
        
        # Console tab
        self._create_console_tab()
        
        # Settings tab
        self._create_settings_tab()
        
        # Set default tab
        self.tabview.set("📋 Orders")
    
    def _create_orders_tab(self):
        """Create orders management tab"""
        
        orders_tab = self.tabview.add("📋 Orders")
        
        # Header frame
        header_frame = ctk.CTkFrame(orders_tab)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        orders_title = ctk.CTkLabel(header_frame, text="Order Queue Management", 
                                  font=ctk.CTkFont(size=18, weight="bold"))
        orders_title.pack(side="left", padx=15, pady=15)
        
        # Action buttons
        action_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        action_frame.pack(side="right", padx=15, pady=10)
        
        add_btn = ctk.CTkButton(action_frame, text="➕ Add Order", width=100, height=32,
                              command=self._add_order)
        add_btn.pack(side="left", padx=5)
        
        edit_btn = ctk.CTkButton(action_frame, text="✏️ Edit", width=80, height=32,
                               command=self._edit_order)
        edit_btn.pack(side="left", padx=5)
        
        duplicate_btn = ctk.CTkButton(action_frame, text="📋 Duplicate", width=100, height=32,
                                    command=self._duplicate_order)
        duplicate_btn.pack(side="left", padx=5)
        
        delete_btn = ctk.CTkButton(action_frame, text="🗑️ Delete", width=80, height=32,
                                 fg_color="#e74c3c", hover_color="#c0392b",
                                 command=self._delete_order)
        delete_btn.pack(side="left", padx=5)
        
        refresh_btn = ctk.CTkButton(action_frame, text="🔄 Refresh", width=80, height=32,
                                  command=self._refresh_orders)
        refresh_btn.pack(side="left", padx=5)
        
        # Order tree view
        self.order_tree = OrderTreeView(orders_tab)
        self.order_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.order_tree.set_selection_callback(self._on_order_select)
        
        # Priority controls
        priority_frame = ctk.CTkFrame(orders_tab)
        priority_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        priority_title = ctk.CTkLabel(priority_frame, text="Priority Control", 
                                    font=ctk.CTkFont(size=14, weight="bold"))
        priority_title.pack(side="left", padx=15, pady=10)
        
        priority_controls = ctk.CTkFrame(priority_frame, fg_color="transparent")
        priority_controls.pack(side="right", padx=15, pady=5)
        
        move_up_btn = ctk.CTkButton(priority_controls, text="⬆️ Move Up", width=100, height=30,
                                  command=self._move_order_up)
        move_up_btn.pack(side="left", padx=5)
        
        move_down_btn = ctk.CTkButton(priority_controls, text="⬇️ Move Down", width=100, height=30,
                                    command=self._move_order_down)
        move_down_btn.pack(side="left", padx=5)
    
    def _create_console_tab(self):
        """Create console tab"""
        
        console_tab = self.tabview.add("📝 Console")
        
        # Console header
        console_header = ctk.CTkFrame(console_tab)
        console_header.pack(fill="x", padx=10, pady=10)
        
        console_title = ctk.CTkLabel(console_header, text="System Console & Logs", 
                                   font=ctk.CTkFont(size=18, weight="bold"))
        console_title.pack(side="left", padx=15, pady=15)
        
        # Console
        self.console = EnhancedConsole(console_tab)
        self.console.pack(fill="both", expand=True, padx=10, pady=(0, 10))
    
    def _create_settings_tab(self):
        """Create settings tab"""
        
        settings_tab = self.tabview.add("⚙️ Settings")
        
        # Settings scroll frame
        settings_scroll = ctk.CTkScrollableFrame(settings_tab)
        settings_scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Discord settings
        discord_settings = ctk.CTkFrame(settings_scroll)
        discord_settings.pack(fill="x", pady=10)
        
        discord_title = ctk.CTkLabel(discord_settings, text="Discord Configuration", 
                                   font=ctk.CTkFont(size=16, weight="bold"))
        discord_title.pack(anchor="w", padx=15, pady=(15, 10))
        
        # Token display (masked)
        token_frame = ctk.CTkFrame(discord_settings, fg_color="transparent")
        token_frame.pack(fill="x", padx=15, pady=5)
        
        token_label = ctk.CTkLabel(token_frame, text="Current Token:", anchor="w")
        token_label.pack(anchor="w")
        
        # Safe token display
        token_display = self.token_manager.current_token if self.token_manager else ""
        masked_token = "*" * (len(token_display) - 10) + token_display[-10:] if len(token_display) > 10 else "Not Set"
        
        self.token_display_label = ctk.CTkLabel(token_frame, text=masked_token, 
                                              font=ctk.CTkFont(family="Courier"))
        self.token_display_label.pack(anchor="w", pady=(5, 15))
        
        # Processing settings
        processing_settings = ctk.CTkFrame(settings_scroll)
        processing_settings.pack(fill="x", pady=10)
        
        processing_title = ctk.CTkLabel(processing_settings, text="Processing Configuration", 
                                      font=ctk.CTkFont(size=16, weight="bold"))
        processing_title.pack(anchor="w", padx=15, pady=(15, 10))
        
        # Delay slider
        delay_frame = ctk.CTkFrame(processing_settings, fg_color="transparent")
        delay_frame.pack(fill="x", padx=15, pady=5)
        
        delay_label = ctk.CTkLabel(delay_frame, text="Delay between items (seconds):", anchor="w")
        delay_label.pack(anchor="w")
        
        self.delay_slider = ctk.CTkSlider(delay_frame, from_=30, to=300, number_of_steps=54,
                                        command=self._update_delay)
        self.delay_slider.pack(fill="x", pady=5)
        self.delay_slider.set(60)
        
        self.delay_value_label = ctk.CTkLabel(delay_frame, text="60 seconds", anchor="w")
        self.delay_value_label.pack(anchor="w", pady=(0, 15))
        
        # Retry settings
        retry_frame = ctk.CTkFrame(processing_settings, fg_color="transparent")
        retry_frame.pack(fill="x", padx=15, pady=(5, 15))
        
        retry_label = ctk.CTkLabel(retry_frame, text="Max retries per item:", anchor="w")
        retry_label.pack(anchor="w")
        
        self.retry_slider = ctk.CTkSlider(retry_frame, from_=1, to=10, number_of_steps=9,
                                        command=self._update_retries)
        self.retry_slider.pack(fill="x", pady=5)
        self.retry_slider.set(3)
        
        self.retry_value_label = ctk.CTkLabel(retry_frame, text="3 retries", anchor="w")
        self.retry_value_label.pack(anchor="w")
    
    def _create_status_bar(self):
        """Create status bar"""
        
        status_bar = ctk.CTkFrame(self, height=40)
        status_bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 20))
        
        self.status_label = ctk.CTkLabel(status_bar, text="🟢 Ready - SirHurt Enhanced Pro v3.0", 
                                       anchor="w")
        self.status_label.pack(side="left", padx=15, pady=10)
        
        self.time_label = ctk.CTkLabel(status_bar, text="", anchor="e")
        self.time_label.pack(side="right", padx=15, pady=10)
    
    def _initialize_components(self):
        """Initialize all components with shared browser"""
        
        # Initialize browser handler first
        self.browser_handler = EnhancedBrowserHandler()
        
        # Initialize token manager with shared browser handler
        self.token_manager = DiscordTokenManager(self._on_token_update, self.browser_handler)
        
        # Initialize Discord monitoring
        self.discord_monitor = EnhancedDiscordMonitor(self.token_manager, self._on_stock_update)
        self.discord_monitor.start_monitoring()
        
        # Initialize queue manager
        self.queue_manager = EnhancedQueueManager(self.data_manager, self.browser_handler)
        self.queue_manager.set_callbacks(
            status_callback=self._log_message,
            progress_callback=self._on_order_progress
        )
        
        # Initialize browser in background
        threading.Thread(target=self._initialize_browser, daemon=True).start()
    
    def _load_initial_data(self):
        """Load initial data and populate GUI"""
        self._refresh_orders()
        self._update_statistics()
    
    def _schedule_updates(self):
        """Schedule periodic GUI updates"""
        self._update_time()
        self._update_statistics()
        self.after(1000, self._schedule_updates)  # Update every second
    
    # Event handlers
    
    def _on_token_update(self, token: str):
        """Handle token update"""
        if hasattr(self, 'token_display_label'):
            masked_token = "*" * (len(token) - 10) + token[-10:] if len(token) > 10 else token
            self.token_display_label.configure(text=masked_token)
        self._log_message("Discord token updated successfully")
    
    def _on_stock_update(self, new_stock: int, message: str):
        """Handle stock update from Discord"""
        if new_stock >= 0:
            old_stock = self.current_stock
            self.current_stock = new_stock
            
            # Update GUI
            color = "#2ecc71" if new_stock > 1000 else "#f39c12" if new_stock > 100 else "#e74c3c"
            self.status_cards['stock'].update_value(f"{new_stock:,} ROBUX", color)
            self.status_cards['discord'].update_value("Connected", "#2ecc71")
            
            # Log change
            if new_stock != old_stock:
                self._log_message(f"📈 Stock updated: {old_stock:,} → {new_stock:,} ROBUX")
            
            # Update queue manager stock
            if self.queue_manager:
                self.queue_manager.update_stock(new_stock)
        
        elif new_stock == -1 and message == "TOKEN_REFRESH_NEEDED":
            # Token refresh needed
            self.status_cards['discord'].update_value("Token Expired", "#e74c3c")
            self._log_message("⚠️ Discord token expired - please refresh")
    
    def _on_order_select(self, order_data: Dict):
        """Handle order selection"""
        self.selected_order = order_data
    
    def _on_order_progress(self, order_data: Dict, completed: int, total: int):
        """Handle order progress update"""
        username = order_data.get('username', 'Unknown')
        self._log_message(f"📋 Order for {username}: {completed}/{total} items completed")
        self._refresh_orders()
    
    # Button handlers
    
    def _toggle_working(self):
        """Toggle working state"""
        if not self.is_working:
            self._start_working()
        else:
            self._stop_working()
    
    def _start_working(self):
        """Start queue processing"""
        if not self.browser_handler.initialized:
            messagebox.showerror("Error", "Please initialize browser first!")
            return
        
        if self.queue_manager.start_processing():
            self.is_working = True
            self.start_btn.configure(text="⏹️ Stop Working", fg_color="#e74c3c")
            self.pause_btn.configure(state="normal")
            self.stop_btn.configure(state="normal")
            self.status_cards['queue'].update_value("Running", "#2ecc71")
            self._log_message("🚀 Started queue processing")
        else:
            messagebox.showerror("Error", "Failed to start queue processing")
    
    def _pause_working(self):
        """Pause/Resume working"""
        if self.queue_manager.is_paused:
            self.queue_manager.resume_processing()
            self.pause_btn.configure(text="⏸️ Pause")
            self.status_cards['queue'].update_value("Running", "#2ecc71")
            self._log_message("▶️ Resumed processing")
        else:
            self.queue_manager.pause_processing()
            self.pause_btn.configure(text="▶️ Resume")
            self.status_cards['queue'].update_value("Paused", "#f39c12")
            self._log_message("⏸️ Paused processing")
    
    def _stop_working(self):
        """Stop queue processing"""
        self.queue_manager.stop_processing()
        self.is_working = False
        self.start_btn.configure(text="▶️ Start Working", fg_color="#2ecc71")
        self.pause_btn.configure(state="disabled", text="⏸️ Pause")
        self.stop_btn.configure(state="disabled")
        self.status_cards['queue'].update_value("Stopped", "#95a5a6")
        self.status_cards['current'].update_value("None", "#95a5a6")
        self._log_message("⏹️ Stopped processing")
    
    def _refresh_token(self):
        """Auto-detect login status and refresh token or show QR"""
        self._log_message("🔄 Auto-detecting Discord login status...")
        
        def auto_detect_and_handle():
            if not self.browser_handler or not self.browser_handler.initialized:
                self._log_message("⚠️ Browser not initialized. Initializing...")
                if not self.browser_handler.initialize():
                    self._log_message("❌ Failed to initialize browser")
                    return
            
            # Try to capture token from existing session first
            token = self.token_manager.auto_capture_token_from_browser()
            
            if token:
                self._log_message("✅ Auto-detected existing Discord login! Token captured.")
                self.status_cards['discord'].update_value("Connected", "#2ecc71")
            else:
                self._log_message("ℹ️ No existing Discord login found. Showing QR login...")
                self.status_cards['discord'].update_value("Need Login", "#f39c12")
                
                # Auto-show QR login
                self.after(0, self._show_qr_login)
        
        threading.Thread(target=auto_detect_and_handle, daemon=True).start()
    
    def _show_qr_login(self):
        """Show QR code login dialog with real Discord QR and auto-detection"""
        self._log_message("🔗 Starting Discord QR login process...")
        
        def qr_login_thread():
            qr_result = self.token_manager.start_qr_login()
            
            if qr_result == "ALREADY_LOGGED_IN":
                self._log_message("✅ Already logged in to Discord!")
                self.status_cards['discord'].update_value("Connected", "#2ecc71")
                return
            elif qr_result and qr_result.endswith('.png'):
                # Show QR dialog with the real Discord QR code
                self.after(0, lambda: self._show_qr_dialog(qr_result))
            else:
                self._log_message("❌ Failed to get Discord QR code. Browser may not be initialized.")
        
        threading.Thread(target=qr_login_thread, daemon=True).start()
    
    def _show_qr_dialog(self, qr_path: str):
        """Show QR code dialog with real Discord QR and better feedback"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("🔗 Discord QR Login - Real Time")
        dialog.geometry("550x650")
        dialog.transient(self)
        dialog.grab_set()
        
        # Title with status
        title_label = ctk.CTkLabel(dialog, text="🔗 Discord Auto-Login QR Code", 
                                 font=ctk.CTkFont(size=20, weight="bold"))
        title_label.pack(pady=20)
        
        # Status indicator
        status_frame = ctk.CTkFrame(dialog)
        status_frame.pack(pady=10, padx=20, fill="x")
        
        status_icon = ctk.CTkLabel(status_frame, text="📱", font=ctk.CTkFont(size=24))
        status_icon.pack(side="left", padx=15, pady=10)
        
        status_text = ctk.CTkLabel(status_frame, text="Real Discord QR Code - Ready to Scan", 
                                 font=ctk.CTkFont(size=14, weight="bold"))
        status_text.pack(side="left", pady=10)
        
        # Instructions
        info_text = """
📋 Instructions:
1. Open Discord mobile app
2. Go to Settings ⚙️ > Scan QR Code  
3. Point camera at QR code below
4. Login completes automatically!

⚡ This is the REAL QR code from Discord login page
🔄 Auto-detecting login status...
        """
        
        info_label = ctk.CTkLabel(dialog, text=info_text.strip(),
                                font=ctk.CTkFont(size=12), 
                                justify="left")
        info_label.pack(pady=10, padx=20)
        
        # QR Code display
        qr_frame = ctk.CTkFrame(dialog)
        qr_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        try:
            if os.path.exists(qr_path):
                from PIL import Image, ImageTk
                qr_image = Image.open(qr_path)
                
                # Resize for better visibility
                qr_image = qr_image.resize((350, 350), Image.Resampling.LANCZOS)
                qr_photo = ImageTk.PhotoImage(qr_image)
                
                qr_label = tk.Label(qr_frame, image=qr_photo, bg=qr_frame._fg_color[1])
                qr_label.image = qr_photo  # Keep a reference
                qr_label.pack(pady=20)
                
                # Status label for real-time updates
                live_status = ctk.CTkLabel(qr_frame, text="👀 Waiting for mobile scan...", 
                                         font=ctk.CTkFont(size=14, weight="bold"),
                                         text_color="#3498db")
                live_status.pack(pady=10)
                
                # Monitor login status with better feedback
                def check_login_status():
                    try:
                        if not self.token_manager.qr_login_active:
                            # Login completed or timed out
                            if self.token_manager.current_token:
                                live_status.configure(text="✅ Login Successful! Token Captured!", 
                                                    text_color="#2ecc71")
                                status_text.configure(text="Discord Login Completed Successfully!")
                                self.status_cards['discord'].update_value("Connected", "#2ecc71")
                                self._log_message("🎉 QR Login successful! Starting stock monitoring...")
                                
                                # Auto-close dialog after 3 seconds
                                dialog.after(3000, dialog.destroy)
                            else:
                                live_status.configure(text="⏰ Login timed out. Please try again.", 
                                                    text_color="#e74c3c")
                                status_text.configure(text="QR Login Timed Out")
                            return
                        
                        # Still waiting, update status
                        dots = "." * ((int(time.time()) % 3) + 1)
                        live_status.configure(text=f"👀 Monitoring for scan{dots}")
                        
                        # Check again in 1 second
                        dialog.after(1000, check_login_status)
                        
                    except:
                        # Dialog might be closed
                        pass
                
                # Start monitoring immediately
                check_login_status()
                
            else:
                error_label = ctk.CTkLabel(qr_frame, text="❌ QR code image not found\nCheck browser initialization", 
                                         text_color="#e74c3c")
                error_label.pack(pady=20)
                
        except Exception as e:
            error_label = ctk.CTkLabel(qr_frame, text=f"❌ Error loading QR code:\n{str(e)}", 
                                     text_color="#e74c3c")
            error_label.pack(pady=20)
        
        # Buttons
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=20)
        
        def refresh_qr():
            self._log_message("🔄 Refreshing QR code...")
            dialog.destroy()
            self._show_qr_login()  # Start over
        
        refresh_btn = ctk.CTkButton(button_frame, text="🔄 Refresh QR", 
                                   command=refresh_qr, width=120,
                                   fg_color="#3498db", hover_color="#2980b9")
        refresh_btn.pack(side="left", padx=10)
        
        close_btn = ctk.CTkButton(button_frame, text="❌ Close", 
                                command=lambda: self._close_qr_dialog(dialog), width=120,
                                fg_color="#95a5a6", hover_color="#7f8c8d")
        close_btn.pack(side="left", padx=10)
        
        # Clean up when dialog closes
        dialog.protocol("WM_DELETE_WINDOW", lambda: self._close_qr_dialog(dialog))
    
    def _close_qr_dialog(self, dialog):
        """Clean up QR dialog properly"""
        try:
            # Stop QR monitoring
            if self.token_manager:
                self.token_manager.qr_login_active = False
            
            # Clean up only QR file - no more full_page.png!
            qr_file = "temp/discord_qr_code.png"
            if os.path.exists(qr_file):
                os.remove(qr_file)
            
            self._log_message("ℹ️ QR login dialog closed")
        except Exception as e:
            print(f"QR dialog cleanup error: {e}")
        
        dialog.destroy()
    
    def _initialize_browser(self):
        """Initialize browser"""
        self.status_cards['browser'].update_value("Initializing...", "#f39c12")
        
        if self.browser_handler.initialize():
            self.status_cards['browser'].update_value("Ready", "#2ecc71")
            self._log_message("🌐 Browser initialized successfully")
        else:
            self.status_cards['browser'].update_value("Failed", "#e74c3c")
            self._log_message("❌ Browser initialization failed")
    
    def _add_order(self):
        """Add new order"""
        self._show_order_dialog()
    
    def _edit_order(self):
        """Edit selected order"""
        if not self.selected_order:
            messagebox.showwarning("Warning", "Please select an order to edit")
            return
        
        self._show_order_dialog(self.selected_order)
    
    def _duplicate_order(self):
        """Duplicate selected order"""
        if not self.selected_order:
            messagebox.showwarning("Warning", "Please select an order to duplicate")
            return
        
        # Create duplicate order data
        new_order_data = {
            'id': str(uuid.uuid4()),
            'username': self.selected_order['username'],
            'session_key': self.selected_order['session_key'],
            'robux_key': self.selected_order['robux_key'],
            'items': [item.copy() for item in self.selected_order.get('items', [])],
            'status': 'waiting',
            'priority': max([o.get('priority', 0) for o in self.data_manager.load_orders()] + [0]) + 1
        }
        
        # Convert to Order object and save
        order_items = []
        for item_data in new_order_data['items']:
            order_items.append(OrderItem(
                link=item_data.get('link', ''),
                amount=item_data.get('amount', 0),
                resend_count=item_data.get('resend_count', 1)
            ))
        
        new_order = Order(
            id=new_order_data['id'],
            username=new_order_data['username'],
            session_key=new_order_data['session_key'],
            robux_key=new_order_data['robux_key'],
            items=order_items,
            priority=new_order_data['priority']
        )
        
        if self.data_manager.save_order(new_order):
            self._log_message(f"📋 Order duplicated for {new_order.username}")
            self._refresh_orders()
        else:
            messagebox.showerror("Error", "Failed to duplicate order")
    
    def _delete_order(self):
        """Delete selected order"""
        if not self.selected_order:
            messagebox.showwarning("Warning", "Please select an order to delete")
            return
        
        username = self.selected_order.get('username', 'Unknown')
        
        if messagebox.askyesno("Confirm Delete", f"Delete order for {username}?"):
            if self.data_manager.delete_order(self.selected_order['id']):
                self._log_message(f"🗑️ Order deleted for {username}")
                self.selected_order = None
                self._refresh_orders()
            else:
                messagebox.showerror("Error", "Failed to delete order")
    
    def _move_order_up(self):
        """Move selected order up in priority"""
        if not self.selected_order:
            messagebox.showwarning("Warning", "Please select an order to move")
            return
        
        # Implementation would require updating priorities in database
        self._log_message("Priority management not yet implemented")
    
    def _move_order_down(self):
        """Move selected order down in priority"""
        if not self.selected_order:
            messagebox.showwarning("Warning", "Please select an order to move")
            return
        
        # Implementation would require updating priorities in database
        self._log_message("Priority management not yet implemented")
    
    def _refresh_orders(self):
        """Refresh order display"""
        orders = self.data_manager.load_orders()
        
        self.order_tree.clear_orders()
        for order in orders:
            # Convert Order object to dict for display
            order_dict = {
                'id': order.id,
                'username': order.username,
                'session_key': order.session_key,
                'robux_key': order.robux_key,
                'items': [asdict(item) for item in order.items],
                'status': order.status.value,
                'priority': order.priority,
                'total_required_robux': order.total_required_robux,
                'sent_count': len([item for item in order.items if item.status == ItemStatus.SUCCESS])
            }
            self.order_tree.add_order(order_dict)
    
    def _show_order_dialog(self, order_data: Dict = None):
        """Show order creation/editing dialog"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Order" if order_data is None else "Edit Order")
        dialog.geometry("800x600")
        dialog.transient(self)
        dialog.grab_set()
        
        # Main frame
        main_frame = ctk.CTkScrollableFrame(dialog)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Order details
        details_frame = ctk.CTkFrame(main_frame)
        details_frame.pack(fill="x", pady=10)
        
        details_title = ctk.CTkLabel(details_frame, text="Order Details", 
                                   font=ctk.CTkFont(size=16, weight="bold"))
        details_title.pack(pady=(15, 10))
        
        # Username
        username_frame = ctk.CTkFrame(details_frame, fg_color="transparent")
        username_frame.pack(fill="x", padx=15, pady=5)
        
        username_label = ctk.CTkLabel(username_frame, text="Roblox Username:", anchor="w")
        username_label.pack(anchor="w")
        
        username_entry = ctk.CTkEntry(username_frame, placeholder_text="Enter Roblox username")
        username_entry.pack(fill="x", pady=(5, 0))
        if order_data:
            username_entry.insert(0, order_data.get('username', ''))
        
        # Session Key
        session_frame = ctk.CTkFrame(details_frame, fg_color="transparent")
        session_frame.pack(fill="x", padx=15, pady=5)
        
        session_label = ctk.CTkLabel(session_frame, text="Session Key:", anchor="w")
        session_label.pack(anchor="w")
        
        session_entry = ctk.CTkEntry(session_frame, show="*", placeholder_text="Enter session key")
        session_entry.pack(fill="x", pady=(5, 0))
        if order_data:
            session_entry.insert(0, order_data.get('session_key', ''))
        
        # Robux Key
        robux_frame = ctk.CTkFrame(details_frame, fg_color="transparent")
        robux_frame.pack(fill="x", padx=15, pady=(5, 15))
        
        robux_label = ctk.CTkLabel(robux_frame, text="Robux Key:", anchor="w")
        robux_label.pack(anchor="w")
        
        robux_entry = ctk.CTkEntry(robux_frame, show="*", placeholder_text="Enter robux key")
        robux_entry.pack(fill="x", pady=(5, 0))
        if order_data:
            robux_entry.insert(0, order_data.get('robux_key', ''))
        
        # Items section
        items_frame = ctk.CTkFrame(main_frame)
        items_frame.pack(fill="both", expand=True, pady=10)
        
        items_title = ctk.CTkLabel(items_frame, text="Order Items", 
                                 font=ctk.CTkFont(size=16, weight="bold"))
        items_title.pack(pady=(15, 10))
        
        # Items list
        items_list = ctk.CTkScrollableFrame(items_frame, height=200)
        items_list.pack(fill="both", expand=True, padx=15, pady=5)
        
        items_data = []
        
        def add_item():
            item_dialog = ctk.CTkToplevel(dialog)
            item_dialog.title("Add Item")
            item_dialog.geometry("500x300")
            item_dialog.transient(dialog)
            item_dialog.grab_set()
            
            # Item form
            form_frame = ctk.CTkFrame(item_dialog)
            form_frame.pack(fill="both", expand=True, padx=20, pady=20)
            
            # Link
            link_label = ctk.CTkLabel(form_frame, text="Item Link:", anchor="w")
            link_label.pack(anchor="w", pady=(10, 5))
            
            link_entry = ctk.CTkEntry(form_frame, placeholder_text="https://www.roblox.com/catalog/...")
            link_entry.pack(fill="x", pady=(0, 10))
            
            # Amount
            amount_label = ctk.CTkLabel(form_frame, text="Amount (Robux to send):", anchor="w")
            amount_label.pack(anchor="w", pady=(0, 5))
            
            amount_entry = ctk.CTkEntry(form_frame, placeholder_text="100")
            amount_entry.pack(fill="x", pady=(0, 10))
            
            # Resend count
            resend_label = ctk.CTkLabel(form_frame, text="Resend Count:", anchor="w")
            resend_label.pack(anchor="w", pady=(0, 5))
            
            resend_entry = ctk.CTkEntry(form_frame, placeholder_text="1")
            resend_entry.pack(fill="x", pady=(0, 20))
            
            def save_item():
                try:
                    link = link_entry.get().strip()
                    amount = int(amount_entry.get().strip())
                    resend = int(resend_entry.get().strip() or "1")
                    
                    if not link or amount <= 0 or resend <= 0:
                        raise ValueError("Invalid input")
                    
                    item_data = {
                        'link': link,
                        'amount': amount,
                        'resend_count': resend
                    }
                    
                    items_data.append(item_data)
                    refresh_items_list()
                    item_dialog.destroy()
                    
                except ValueError:
                    messagebox.showerror("Error", "Please enter valid values")
            
            save_btn = ctk.CTkButton(form_frame, text="Add Item", command=save_item)
            save_btn.pack(pady=10)
        
        def refresh_items_list():
            for widget in items_list.winfo_children():
                widget.destroy()
            
            for i, item_data in enumerate(items_data):
                item_frame = ctk.CTkFrame(items_list)
                item_frame.pack(fill="x", pady=2)
                
                # Calculate required robux
                required = math.ceil(item_data['amount'] / 0.7) * item_data['resend_count']
                
                item_text = f"{item_data['link'][:50]}... | Amount: {item_data['amount']} | Resend: {item_data['resend_count']} | Required: {required}"
                
                item_label = ctk.CTkLabel(item_frame, text=item_text, anchor="w")
                item_label.pack(side="left", padx=10, pady=5)
                
                def remove_item(index=i):
                    items_data.pop(index)
                    refresh_items_list()
                
                remove_btn = ctk.CTkButton(item_frame, text="Remove", width=80, height=25,
                                         fg_color="#e74c3c", command=remove_item)
                remove_btn.pack(side="right", padx=10, pady=5)
        
        # Load existing items if editing
        if order_data:
            for item in order_data.get('items', []):
                items_data.append(item.copy())
            refresh_items_list()
        
        # Items buttons
        items_btn_frame = ctk.CTkFrame(items_frame, fg_color="transparent")
        items_btn_frame.pack(fill="x", padx=15, pady=(5, 15))
        
        add_item_btn = ctk.CTkButton(items_btn_frame, text="Add Item", command=add_item)
        add_item_btn.pack(side="left", padx=5)
        
        # Dialog buttons
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=10)
        
        def save_order():
            try:
                username = username_entry.get().strip()
                session_key = session_entry.get().strip()
                robux_key = robux_entry.get().strip()
                
                if not all([username, session_key, robux_key]):
                    raise ValueError("All fields are required")
                
                if not items_data:
                    raise ValueError("Add at least one item")
                
                # Create order items
                order_items = []
                for item_data in items_data:
                    order_items.append(OrderItem(
                        link=item_data['link'],
                        amount=item_data['amount'],
                        resend_count=item_data['resend_count']
                    ))
                
                # Create or update order
                if order_data is None:
                    new_order = Order(
                        id=str(uuid.uuid4()),
                        username=username,
                        session_key=session_key,
                        robux_key=robux_key,
                        items=order_items,
                        priority=max([o.priority for o in self.data_manager.load_orders()] + [0]) + 1
                    )
                else:
                    # Load existing order and update it
                    existing_orders = self.data_manager.load_orders()
                    existing_order = next((o for o in existing_orders if o.id == order_data['id']), None)
                    
                    if existing_order:
                        new_order = Order(
                            id=existing_order.id,
                            username=username,
                            session_key=session_key,
                            robux_key=robux_key,
                            items=order_items,
                            status=existing_order.status,
                            priority=existing_order.priority,
                            created_at=existing_order.created_at,
                            total_sent=existing_order.total_sent,
                            retry_count=existing_order.retry_count
                        )
                    else:
                        raise ValueError("Order not found for editing")
                
                if self.data_manager.save_order(new_order):
                    action = "updated" if order_data else "created"
                    self._log_message(f"📋 Order {action} for {username}")
                    self._refresh_orders()
                    dialog.destroy()
                else:
                    messagebox.showerror("Error", "Failed to save order")
                
            except ValueError as e:
                messagebox.showerror("Error", str(e))
        
        save_btn = ctk.CTkButton(button_frame, text="Save Order", 
                               fg_color="#2ecc71", hover_color="#27ae60",
                               command=save_order, width=120)
        save_btn.pack(side="right", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancel", 
                                 fg_color="#95a5a6", hover_color="#7f8c8d",
                                 command=dialog.destroy, width=120)
        cancel_btn.pack(side="right", padx=5)
    
    def _update_delay(self, value):
        """Update processing delay"""
        delay = int(value)
        self.delay_value_label.configure(text=f"{delay} seconds")
        if self.queue_manager:
            self.queue_manager.delay_between_items = delay
    
    def _update_retries(self, value):
        """Update max retries"""
        retries = int(value)
        self.retry_value_label.configure(text=f"{retries} retries")
        if self.queue_manager:
            self.queue_manager.max_retries = retries
    
    def _update_statistics(self):
        """Update statistics display"""
        try:
            orders = self.data_manager.load_orders()
            
            total_orders = len(orders)
            eligible_orders = len([o for o in orders if o.check_eligibility(self.current_stock)])
            completed_orders = len([o for o in orders if o.status == OrderStatus.SUCCESS])
            
            self.status_cards['total_orders'].update_value(str(total_orders))
            self.status_cards['eligible'].update_value(str(eligible_orders))
            self.status_cards['completed'].update_value(str(completed_orders))
        except Exception as e:
            pass  # Ignore statistics update errors
    
    def _update_time(self):
        """Update time display"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.configure(text=current_time)
    
    def _log_message(self, message: str, level: str = "INFO"):
        """Log message to console and database"""
        if self.console:
            self.console.add_log(level, message)
        
        self.data_manager.log_message(LogLevel(level), message)
    
    def _on_closing(self):
        """Handle application closing"""
        if self.is_working:
            if not messagebox.askyesno("Exit", "Processing is active. Are you sure you want to exit?"):
                return
        
        # Cleanup
        if self.queue_manager:
            self.queue_manager.stop_processing()
        
        if self.discord_monitor:
            self.discord_monitor.stop_monitoring()
        
        if self.browser_handler:
            self.browser_handler.cleanup()
        
        if self.token_manager:
            self.token_manager.cleanup_browser()
        
        self.destroy()

# ==============================================
# MAIN ENTRY POINT
# ==============================================

def main():
    """Main entry point"""
    try:
        # Ensure required directories exist
        os.makedirs("data", exist_ok=True)
        os.makedirs("backup", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        
        # Create and run application
        app = SirHurtEnhancedApp()
        app.mainloop()
        
    except Exception as e:
        print(f"Application error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()