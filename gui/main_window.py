"""
Main application window with modern GUI and comprehensive features
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import threading
import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime

# Import core components
from core.database import DatabaseManager
from core.discord_monitor import DiscordMonitor
from core.browser_handler import BrowserHandler
from core.queue_manager import QueueManager, OrderStatus

# Import GUI components
from gui.components import (
    ModernButton, StatusIndicator, ProgressCard, InfoCard, 
    ConfirmDialog, TabView, ModernTreeview
)
from gui.console_widget import ModernConsole, set_global_console
from gui.order_forms import OrderForm, QuickAddDialog

# Import utilities
from utils.logger import Logger, main_logger
from utils.validators import InputValidator
from config.discord_config import DiscordConfig

class MainWindow(ctk.CTk):
    """Main application window with modern interface"""
    
    def __init__(self):
        super().__init__()
        
        # Initialize logger
        self.logger = Logger("MainWindow")
        
        # Load configuration
        self._load_config()
        
        # Initialize core components
        self.db_manager = DatabaseManager()
        self.discord_monitor = None
        self.browser_handler = None
        self.queue_manager = None
        
        # Application state
        self.current_stock = 0
        self.is_working = False
        self.selected_order = None
        
        # GUI components
        self.console = None
        self.order_treeview = None
        self.status_indicators = {}
        self.progress_cards = {}
        self.info_cards = {}
        
        # Setup window and GUI
        self._setup_window()
        self._setup_gui()
        self._initialize_components()
        self._setup_callbacks()
        
        # Start Discord monitoring immediately
        self._start_discord_monitoring()
        
        # Load saved orders
        self._refresh_order_list()
        
        self.logger.success("SirHurt Pro Auto-Buyer initialized successfully")
    
    def _load_config(self):
        """Load application configuration"""
        try:
            with open('config/settings.json', 'r') as f:
                self.config = json.load(f)
        except Exception as e:
            self.logger.error(f"Failed to load config: {str(e)}")
            # Use default config
            self.config = {
                "app": {"title": "SirHurt Pro Auto-Buyer", "theme": "dark-blue"},
                "discord": {"monitor_interval": 1.0},
                "browser": {"driver_path": "C:\\WebDrivers\\msedgedriver.exe"},
                "processing": {"default_delay": 60}
            }
    
    def _setup_window(self):
        """Setup main window properties"""
        self.title(self.config['app']['title'])
        self.geometry("1400x900")
        self.minsize(1200, 800)
        
        # Set theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _setup_gui(self):
        """Setup main GUI layout"""
        
        # Sidebar
        self._create_sidebar()
        
        # Main content area
        self._create_main_content()
        
        # Status bar
        self._create_status_bar()
    
    def _create_sidebar(self):
        """Create sidebar with controls and status"""
        
        self.sidebar_frame = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1)
        
        # App title
        title_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="SirHurt Pro", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # Discord status
        discord_frame = ctk.CTkFrame(self.sidebar_frame)
        discord_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        discord_label = ctk.CTkLabel(discord_frame, text="Discord Monitor", 
                                   font=ctk.CTkFont(size=14, weight="bold"))
        discord_label.pack(pady=(10, 5))
        
        self.status_indicators['discord'] = StatusIndicator(discord_frame, "Connecting...")
        self.status_indicators['discord'].pack(pady=(0, 10))
        
        # Current stock display
        self.info_cards['stock'] = InfoCard(self.sidebar_frame, "Current Stock", "0 ROBUX", "💰")
        self.info_cards['stock'].grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        # Browser status
        browser_frame = ctk.CTkFrame(self.sidebar_frame)
        browser_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        
        browser_label = ctk.CTkLabel(browser_frame, text="Browser Status", 
                                   font=ctk.CTkFont(size=14, weight="bold"))
        browser_label.pack(pady=(10, 5))
        
        self.status_indicators['browser'] = StatusIndicator(browser_frame, "Not Initialized")
        self.status_indicators['browser'].pack(pady=(0, 5))
        
        init_browser_btn = ModernButton(browser_frame, text="Initialize Browser", 
                                      command=self._initialize_browser)
        init_browser_btn.pack(pady=(0, 10))
        
        # Control buttons
        control_frame = ctk.CTkFrame(self.sidebar_frame)
        control_frame.grid(row=4, column=0, padx=20, pady=10, sticky="ew")
        
        control_label = ctk.CTkLabel(control_frame, text="Queue Control", 
                                   font=ctk.CTkFont(size=14, weight="bold"))
        control_label.pack(pady=(10, 5))
        
        self.start_button = ModernButton(control_frame, text="Start Working", 
                                       variant="success", command=self._toggle_working)
        self.start_button.pack(fill="x", padx=10, pady=5)
        
        self.pause_button = ModernButton(control_frame, text="Pause", 
                                       variant="warning", command=self._pause_processing,
                                       state="disabled")
        self.pause_button.pack(fill="x", padx=10, pady=5)
        
        self.stop_button = ModernButton(control_frame, text="Stop", 
                                      variant="danger", command=self._stop_processing,
                                      state="disabled")
        self.stop_button.pack(fill="x", padx=10, pady=(5, 10))
        
        # Queue statistics
        stats_frame = ctk.CTkFrame(self.sidebar_frame)
        stats_frame.grid(row=5, column=0, padx=20, pady=10, sticky="ew")
        
        stats_label = ctk.CTkLabel(stats_frame, text="Queue Statistics", 
                                 font=ctk.CTkFont(size=14, weight="bold"))
        stats_label.pack(pady=(10, 5))
        
        self.info_cards['queue_count'] = InfoCard(stats_frame, "Total Orders", "0", "📋")
        self.info_cards['queue_count'].pack(fill="x", padx=10, pady=2)
        
        self.info_cards['current_order'] = InfoCard(stats_frame, "Current Order", "None", "⚡")
        self.info_cards['current_order'].pack(fill="x", padx=10, pady=(2, 10))
        
        # Order management buttons
        order_frame = ctk.CTkFrame(self.sidebar_frame)
        order_frame.grid(row=6, column=0, padx=20, pady=10, sticky="ew")
        
        order_label = ctk.CTkLabel(order_frame, text="Order Management", 
                                 font=ctk.CTkFont(size=14, weight="bold"))
        order_label.pack(pady=(10, 5))
        
        add_order_btn = ModernButton(order_frame, text="Add Order", variant="primary",
                                   command=self._add_order)
        add_order_btn.pack(fill="x", padx=10, pady=2)
        
        quick_add_btn = ModernButton(order_frame, text="Quick Add", variant="primary",
                                   command=self._quick_add_order)
        quick_add_btn.pack(fill="x", padx=10, pady=2)
        
        edit_order_btn = ModernButton(order_frame, text="Edit Selected", variant="secondary",
                                    command=self._edit_selected_order)
        edit_order_btn.pack(fill="x", padx=10, pady=2)
        
        duplicate_btn = ModernButton(order_frame, text="Duplicate", variant="secondary",
                                   command=self._duplicate_selected_order)
        duplicate_btn.pack(fill="x", padx=10, pady=2)
        
        delete_order_btn = ModernButton(order_frame, text="Delete Selected", variant="danger",
                                      command=self._delete_selected_order)
        delete_order_btn.pack(fill="x", padx=10, pady=(2, 10))
        
        # Priority controls
        priority_frame = ctk.CTkFrame(self.sidebar_frame)
        priority_frame.grid(row=7, column=0, padx=20, pady=10, sticky="ew")
        
        priority_label = ctk.CTkLabel(priority_frame, text="Priority Control", 
                                    font=ctk.CTkFont(size=14, weight="bold"))
        priority_label.pack(pady=(10, 5))
        
        priority_btn_frame = ctk.CTkFrame(priority_frame, fg_color="transparent")
        priority_btn_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        move_up_btn = ModernButton(priority_btn_frame, text="Move Up ▲", 
                                 command=self._move_order_up, width=130)
        move_up_btn.pack(side="left", padx=(0, 5))
        
        move_down_btn = ModernButton(priority_btn_frame, text="Move Down ▼", 
                                   command=self._move_order_down, width=130)
        move_down_btn.pack(side="right", padx=(5, 0))
    
    def _create_main_content(self):
        """Create main content area with tabs"""
        
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=(0, 20), pady=20)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # Create tabview
        self.tabview = TabView(self.main_frame)
        self.tabview.grid(row=0, column=0, sticky="nsew")
        
        # Orders tab
        self._create_orders_tab()
        
        # Console tab
        self._create_console_tab()
        
        # Settings tab
        self._create_settings_tab()
        
        # Set default tab
        self.tabview.set("Orders")
    
    def _create_orders_tab(self):
        """Create orders management tab"""
        
        orders_tab = self.tabview.add("Orders")
        orders_tab.grid_rowconfigure(1, weight=1)
        orders_tab.grid_columnconfigure(0, weight=1)
        
        # Header with refresh button
        header_frame = ctk.CTkFrame(orders_tab)
        header_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        
        orders_title = ctk.CTkLabel(header_frame, text="Order Queue", 
                                  font=ctk.CTkFont(size=18, weight="bold"))
        orders_title.pack(side="left", padx=10, pady=10)
        
        refresh_btn = ModernButton(header_frame, text="Refresh", width=80,
                                 command=self._refresh_order_list)
        refresh_btn.pack(side="right", padx=10, pady=10)
        
        # Order treeview
        tree_frame = ctk.CTkFrame(orders_tab)
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        columns = ["Priority", "Username", "Items", "Status", "Progress", "Total Robux"]
        self.order_treeview = ModernTreeview(tree_frame, columns)
        self.order_treeview.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.order_treeview.set_select_callback(self._on_order_select)
    
    def _create_console_tab(self):
        """Create console tab"""
        
        console_tab = self.tabview.add("Console")
        console_tab.grid_rowconfigure(0, weight=1)
        console_tab.grid_columnconfigure(0, weight=1)
        
        # Console widget
        self.console = ModernConsole(console_tab)
        self.console.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Set as global console
        set_global_console(self.console)
    
    def _create_settings_tab(self):
        """Create settings tab"""
        
        settings_tab = self.tabview.add("Settings")
        
        # Discord settings
        discord_frame = ctk.CTkFrame(settings_tab)
        discord_frame.pack(fill="x", padx=10, pady=10)
        
        discord_title = ctk.CTkLabel(discord_frame, text="Discord Settings", 
                                   font=ctk.CTkFont(size=16, weight="bold"))
        discord_title.pack(anchor="w", padx=10, pady=(10, 5))
        
        # Discord token
        token_frame = ctk.CTkFrame(discord_frame, fg_color="transparent")
        token_frame.pack(fill="x", padx=10, pady=5)
        
        token_label = ctk.CTkLabel(token_frame, text="Discord Token:")
        token_label.pack(anchor="w")
        
        self.token_entry = ctk.CTkEntry(token_frame, show="*", width=400)
        self.token_entry.pack(fill="x", pady=(0, 5))
        
        # Channel ID
        channel_frame = ctk.CTkFrame(discord_frame, fg_color="transparent")
        channel_frame.pack(fill="x", padx=10, pady=(5, 10))
        
        channel_label = ctk.CTkLabel(channel_frame, text="Channel ID:")
        channel_label.pack(anchor="w")
        
        self.channel_entry = ctk.CTkEntry(channel_frame, width=200)
        self.channel_entry.pack(anchor="w", pady=(0, 5))
        
        update_discord_btn = ModernButton(discord_frame, text="Update Discord Config",
                                        command=self._update_discord_config)
        update_discord_btn.pack(anchor="w", padx=10, pady=(0, 10))
        
        # Processing settings
        processing_frame = ctk.CTkFrame(settings_tab)
        processing_frame.pack(fill="x", padx=10, pady=10)
        
        processing_title = ctk.CTkLabel(processing_frame, text="Processing Settings", 
                                      font=ctk.CTkFont(size=16, weight="bold"))
        processing_title.pack(anchor="w", padx=10, pady=(10, 5))
        
        # Item delay
        delay_frame = ctk.CTkFrame(processing_frame, fg_color="transparent")
        delay_frame.pack(fill="x", padx=10, pady=(5, 10))
        
        delay_label = ctk.CTkLabel(delay_frame, text="Delay between items (seconds):")
        delay_label.pack(anchor="w")
        
        self.delay_slider = ctk.CTkSlider(delay_frame, from_=30, to=300, number_of_steps=27)
        self.delay_slider.pack(fill="x", pady=(5, 0))
        self.delay_slider.set(60)  # Default 60 seconds
        
        self.delay_value_label = ctk.CTkLabel(delay_frame, text="60s")
        self.delay_value_label.pack(anchor="w")
        
        self.delay_slider.configure(command=self._update_delay_label)
        
        # Load initial values
        self._load_settings_values()
    
    def _create_status_bar(self):
        """Create status bar at bottom"""
        
        self.status_bar = ctk.CTkFrame(self, height=30)
        self.status_bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 20))
        
        self.status_label = ctk.CTkLabel(self.status_bar, text="Ready", anchor="w")
        self.status_label.pack(side="left", padx=10, pady=5)
        
        self.time_label = ctk.CTkLabel(self.status_bar, text="", anchor="e")
        self.time_label.pack(side="right", padx=10, pady=5)
        
        # Update time every second
        self._update_time()
    
    def _initialize_components(self):
        """Initialize core application components"""
        
        # Initialize browser handler
        self._initialize_browser()
        
        # Initialize queue manager
        if self.browser_handler:
            self.queue_manager = QueueManager(self.db_manager, self.browser_handler, self.config)
            self.queue_manager.set_callbacks(
                on_order_start=self._on_order_start,
                on_order_complete=self._on_order_complete,
                on_item_start=self._on_item_start,
                on_item_complete=self._on_item_complete,
                on_status_change=self._on_status_change
            )
            self.logger.success("Queue manager initialized")
        
        # Set database manager for logger
        main_logger.set_db_manager(self.db_manager)
    
    def _setup_callbacks(self):
        """Setup callback functions"""
        
        # Update GUI every second
        self._schedule_gui_update()
    
    def _start_discord_monitoring(self):
        """Start Discord monitoring"""
        
        self.discord_monitor = DiscordMonitor(self._on_stock_update)
        self.discord_monitor.start_monitoring()
        
        self.status_indicators['discord'].set_status("info", "Monitoring active")
        self.logger.success("Discord monitoring started")
    
    def _initialize_browser(self):
        """Initialize browser handler"""
        
        def init_browser_thread():
            try:
                self.status_indicators['browser'].set_status("warning", "Initializing...")
                
                self.browser_handler = BrowserHandler(self.config['browser'])
                success = self.browser_handler.initialize_browser()
                
                if success:
                    self.status_indicators['browser'].set_status("online", "Ready")
                    self.logger.success("Browser initialized successfully")
                else:
                    self.status_indicators['browser'].set_status("offline", "Failed to initialize")
                    self.logger.error("Browser initialization failed")
                
            except Exception as e:
                self.status_indicators['browser'].set_status("offline", f"Error: {str(e)}")
                self.logger.error(f"Browser initialization error: {str(e)}")
        
        threading.Thread(target=init_browser_thread, daemon=True).start()
    
    # Event handlers and callbacks
    
    def _on_stock_update(self, new_stock: int, message: str):
        """Handle Discord stock update"""
        old_stock = self.current_stock
        self.current_stock = new_stock
        
        # Update stock display
        self.info_cards['stock'].update_value(f"{new_stock:,} ROBUX", 
                                            "#2ecc71" if new_stock > 1000 else "#f39c12" if new_stock > 100 else "#e74c3c")
        
        # Log stock change
        if new_stock != old_stock:
            self.console.add_log("SUCCESS", f"Stock updated: {old_stock:,} → {new_stock:,}", "Discord")
    
    def _on_order_select(self, item):
        """Handle order selection in treeview"""
        if item:
            self.selected_order = item
            self.logger.debug(f"Selected order: {item.get('values', [])}")
    
    def _on_order_start(self, order: Dict[str, Any]):
        """Handle order processing start"""
        username = order.get('username', 'Unknown')
        self.console.add_log("INFO", f"Started processing order for {username}", "Queue")
        self.info_cards['current_order'].update_value(username, "#3498db")
    
    def _on_order_complete(self, order: Dict[str, Any], successful_items: int, total_items: int):
        """Handle order processing completion"""
        username = order.get('username', 'Unknown')
        self.console.add_log("SUCCESS", f"Completed order for {username}: {successful_items}/{total_items} items successful", "Queue")
        self.info_cards['current_order'].update_value("None", "#95a5a6")
        self._refresh_order_list()
    
    def _on_item_start(self, order: Dict[str, Any], item: Dict[str, Any]):
        """Handle item processing start"""
        link = item.get('link', '')[:50] + "..." if len(item.get('link', '')) > 50 else item.get('link', '')
        amount = item.get('amount', 0)
        self.console.add_log("INFO", f"Processing item: {link} (Amount: {amount})", "Browser")
    
    def _on_item_complete(self, order: Dict[str, Any], item: Dict[str, Any], success: bool, result: Dict[str, Any]):
        """Handle item processing completion"""
        link = item.get('link', '')[:50] + "..." if len(item.get('link', '')) > 50 else item.get('link', '')
        username = order.get('username', 'Unknown')
        
        if success:
            sent_amount = result.get('sent_amount', 0)
            message = result.get('message', 'Success')
            self.console.add_log("SUCCESS", f"✓ {username}: Sent {sent_amount} robux for {link} - {message}", "Browser")
        else:
            error_msg = result.get('message', 'Failed')
            self.console.add_log("ERROR", f"✗ {username}: Failed to process {link} - {error_msg}", "Browser")
    
    def _on_status_change(self, status: str, details: Dict[str, Any]):
        """Handle queue status change"""
        self.console.add_log("INFO", f"Queue status changed: {status}", "Queue")
        
        # Update GUI based on status
        if status == "processing_started":
            self.start_button.configure(text="Stop Working", variant="danger")
            self.pause_button.configure(state="normal")
            self.stop_button.configure(state="normal")
            
        elif status in ["processing_stopped", "processing_paused"]:
            if status == "processing_stopped":
                self.start_button.configure(text="Start Working", variant="success")
                self.pause_button.configure(state="disabled")
                self.stop_button.configure(state="disabled")
            
            self.info_cards['current_order'].update_value("None", "#95a5a6")
    
    # Button handlers
    
    def _toggle_working(self):
        """Toggle working state"""
        if not self.is_working:
            self._start_working()
        else:
            self._stop_working()
    
    def _start_working(self):
        """Start queue processing"""
        if not self.browser_handler or not self.browser_handler.is_initialized:
            ConfirmDialog.show_error("Browser Not Ready", "Please initialize browser first")
            return
        
        if not self.queue_manager:
            ConfirmDialog.show_error("System Not Ready", "Queue manager not initialized")
            return
        
        # Check if there are any orders
        orders = self.db_manager.get_all_orders()
        waiting_orders = [o for o in orders if o['status'] == OrderStatus.WAITING.value]
        
        if not waiting_orders:
            ConfirmDialog.show_warning("No Orders", "No orders in queue to process")
            return
        
        # Start processing
        success = self.queue_manager.start_processing(self.current_stock)
        
        if success:
            self.is_working = True
            self.status_label.configure(text="Processing queue...")
            self.console.add_log("SUCCESS", "Started queue processing", "System")
        else:
            ConfirmDialog.show_error("Start Failed", "Failed to start queue processing")
    
    def _stop_working(self):
        """Stop queue processing"""
        if self.queue_manager:
            self.queue_manager.stop_processing()
        
        self.is_working = False
        self.status_label.configure(text="Ready")
        self.console.add_log("INFO", "Stopped queue processing", "System")
    
    def _pause_processing(self):
        """Pause queue processing"""
        if self.queue_manager:
            if self.queue_manager.is_paused:
                self.queue_manager.resume_processing()
                self.pause_button.configure(text="Pause")
            else:
                self.queue_manager.pause_processing()
                self.pause_button.configure(text="Resume")
    
    def _stop_processing(self):
        """Stop processing completely"""
        self._stop_working()
    
    # Order management
    
    def _add_order(self):
        """Add new order"""
        def on_save(order_data):
            try:
                order_id = self.db_manager.save_order(order_data)
                if order_id > 0:
                    self.console.add_log("SUCCESS", f"Added new order for {order_data['username']}", "Orders")
                    self._refresh_order_list()
                    return True
                else:
                    return False
            except Exception as e:
                self.logger.error(f"Error saving order: {str(e)}")
                return False
        
        OrderForm(self, on_save=on_save)
    
    def _quick_add_order(self):
        """Quick add order"""
        def on_save(order_data):
            try:
                order_id = self.db_manager.save_order(order_data)
                if order_id > 0:
                    self.console.add_log("SUCCESS", f"Quick added order for {order_data['username']}", "Orders")
                    self._refresh_order_list()
                    return True
                else:
                    return False
            except Exception as e:
                self.logger.error(f"Error saving quick order: {str(e)}")
                return False
        
        QuickAddDialog(self, on_save=on_save)
    
    def _edit_selected_order(self):
        """Edit selected order"""
        if not self.selected_order:
            ConfirmDialog.show_warning("No Selection", "Please select an order to edit")
            return
        
        # Get full order data
        order_id = self.selected_order.get('id')
        if not order_id:
            return
        
        orders = self.db_manager.get_all_orders()
        order_data = next((o for o in orders if o['id'] == order_id), None)
        
        if not order_data:
            ConfirmDialog.show_error("Error", "Order not found")
            return
        
        def on_save(updated_order_data):
            try:
                # Update order in database
                # This would require an update method in DatabaseManager
                success = self._update_order_in_db(updated_order_data)
                if success:
                    self.console.add_log("SUCCESS", f"Updated order for {updated_order_data['username']}", "Orders")
                    self._refresh_order_list()
                    return True
                else:
                    return False
            except Exception as e:
                self.logger.error(f"Error updating order: {str(e)}")
                return False
        
        OrderForm(self, order_data=order_data, on_save=on_save)
    
    def _duplicate_selected_order(self):
        """Duplicate selected order"""
        if not self.selected_order:
            ConfirmDialog.show_warning("No Selection", "Please select an order to duplicate")
            return
        
        order_id = self.selected_order.get('id')
        if not order_id:
            return
        
        try:
            new_order_id = self.db_manager.duplicate_order(order_id)
            if new_order_id > 0:
                self.console.add_log("SUCCESS", "Order duplicated successfully", "Orders")
                self._refresh_order_list()
            else:
                ConfirmDialog.show_error("Error", "Failed to duplicate order")
        
        except Exception as e:
            self.logger.error(f"Error duplicating order: {str(e)}")
            ConfirmDialog.show_error("Error", f"Failed to duplicate order: {str(e)}")
    
    def _delete_selected_order(self):
        """Delete selected order"""
        if not self.selected_order:
            ConfirmDialog.show_warning("No Selection", "Please select an order to delete")
            return
        
        username = self.selected_order.get('values', ['', 'Unknown'])[1]
        
        if not ConfirmDialog.ask_yes_no("Delete Order", f"Are you sure you want to delete the order for {username}?"):
            return
        
        order_id = self.selected_order.get('id')
        if not order_id:
            return
        
        try:
            success = self.db_manager.delete_order(order_id)
            if success:
                self.console.add_log("SUCCESS", f"Deleted order for {username}", "Orders")
                self._refresh_order_list()
                self.selected_order = None
            else:
                ConfirmDialog.show_error("Error", "Failed to delete order")
        
        except Exception as e:
            self.logger.error(f"Error deleting order: {str(e)}")
            ConfirmDialog.show_error("Error", f"Failed to delete order: {str(e)}")
    
    def _move_order_up(self):
        """Move selected order up in priority"""
        if not self.selected_order:
            ConfirmDialog.show_warning("No Selection", "Please select an order to move")
            return
        
        # This would require implementing priority update in DatabaseManager
        self.console.add_log("INFO", "Priority adjustment not yet implemented", "Orders")
    
    def _move_order_down(self):
        """Move selected order down in priority"""
        if not self.selected_order:
            ConfirmDialog.show_warning("No Selection", "Please select an order to move")
            return
        
        # This would require implementing priority update in DatabaseManager
        self.console.add_log("INFO", "Priority adjustment not yet implemented", "Orders")
    
    def _refresh_order_list(self):
        """Refresh order list display"""
        try:
            orders = self.db_manager.get_all_orders()
            
            # Clear existing items
            self.order_treeview.clear_items()
            
            # Add orders to treeview
            for order in orders:
                items_count = len(order.get('items', []))
                total_robux = sum(item.get('amount', 0) for item in order.get('items', []))
                sent_count = order.get('sent_count', 0)
                progress = f"{sent_count}/{items_count}"
                
                # Format status with color indication
                status = order.get('status', 'unknown').title()
                
                values = [
                    str(order.get('priority', 0)),
                    order.get('username', 'Unknown'),
                    str(items_count),
                    status,
                    progress,
                    f"{total_robux:,}"
                ]
                
                self.order_treeview.insert_item(values, order)
            
            # Update queue count
            waiting_count = len([o for o in orders if o['status'] == OrderStatus.WAITING.value])
            self.info_cards['queue_count'].update_value(str(waiting_count), "#3498db")
            
        except Exception as e:
            self.logger.error(f"Error refreshing order list: {str(e)}")
    
    # Settings handlers
    
    def _load_settings_values(self):
        """Load current settings into forms"""
        try:
            discord_config = DiscordConfig()
            self.token_entry.insert(0, discord_config.AUTH_TOKEN[-20:] + "...")  # Show last 20 chars
            self.channel_entry.insert(0, discord_config.CHANNEL_ID)
        except Exception as e:
            self.logger.error(f"Error loading settings: {str(e)}")
    
    def _update_discord_config(self):
        """Update Discord configuration"""
        token = self.token_entry.get()
        channel_id = self.channel_entry.get()
        
        if not token or not channel_id:
            ConfirmDialog.show_error("Invalid Input", "Please enter both token and channel ID")
            return
        
        try:
            if self.discord_monitor:
                self.discord_monitor.update_config(token, channel_id)
                self.console.add_log("SUCCESS", "Discord configuration updated", "Settings")
            else:
                ConfirmDialog.show_error("Error", "Discord monitor not initialized")
        
        except Exception as e:
            self.logger.error(f"Error updating Discord config: {str(e)}")
            ConfirmDialog.show_error("Error", f"Failed to update Discord config: {str(e)}")
    
    def _update_delay_label(self, value):
        """Update delay slider label"""
        delay_value = int(value)
        self.delay_value_label.configure(text=f"{delay_value}s")
        
        # Update queue manager if available
        if self.queue_manager:
            self.queue_manager.update_item_delay(delay_value)
    
    # Utility methods
    
    def _update_order_in_db(self, order_data: Dict[str, Any]) -> bool:
        """Update existing order in database"""
        # This is a simplified implementation
        # In a full implementation, you'd need proper update methods
        try:
            # Delete old order and create new one (simplified approach)
            if 'id' in order_data and order_data['id']:
                self.db_manager.delete_order(order_data['id'])
            
            new_id = self.db_manager.save_order(order_data)
            return new_id > 0
        
        except Exception as e:
            self.logger.error(f"Error updating order in database: {str(e)}")
            return False
    
    def _schedule_gui_update(self):
        """Schedule periodic GUI updates"""
        self._update_gui()
        self.after(1000, self._schedule_gui_update)  # Update every second
    
    def _update_gui(self):
        """Update GUI elements"""
        try:
            # Update queue statistics if queue manager is available
            if self.queue_manager:
                summary = self.queue_manager.get_queue_summary()
                status = self.queue_manager.get_status()
                
                # Update current processing info
                if status.get('current_order'):
                    self.info_cards['current_order'].update_value(status['current_order'], "#3498db")
                else:
                    self.info_cards['current_order'].update_value("None", "#95a5a6")
        
        except Exception as e:
            self.logger.debug(f"Error updating GUI: {str(e)}")
    
    def _update_time(self):
        """Update time display"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.configure(text=current_time)
        self.after(1000, self._update_time)
    
    def _on_closing(self):
        """Handle application closing"""
        
        if self.is_working:
            if not ConfirmDialog.ask_yes_no("Exit Application", 
                                           "Processing is still running. Are you sure you want to exit?"):
                return
        
        self.logger.info("Shutting down application...")
        
        # Stop all processing
        if self.queue_manager:
            self.queue_manager.stop_processing()
        
        # Stop Discord monitoring
        if self.discord_monitor:
            self.discord_monitor.stop_monitoring()
        
        # Clean up browser
        if self.browser_handler:
            self.browser_handler.cleanup_browser()
        
        self.logger.info("Application shutdown complete")
        self.destroy()