"""
Order creation and editing forms with validation
"""
import customtkinter as ctk
import tkinter as tk
from typing import Dict, List, Optional, Callable, Any
from gui.components import ModernButton, ModernEntry, ConfirmDialog, ScrollableFrame
from utils.validators import InputValidator
from utils.logger import Logger

class ItemWidget(ctk.CTkFrame):
    """Widget for individual item in an order"""
    
    def __init__(self, parent, item_data: Optional[Dict] = None, 
                 on_remove: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.logger = Logger("ItemWidget")
        self.on_remove = on_remove
        self.item_id = item_data.get('id') if item_data else None
        
        self._setup_ui()
        
        if item_data:
            self.load_item_data(item_data)
    
    def _setup_ui(self):
        """Setup item widget UI"""
        
        # Header with remove button
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=5, pady=(5, 0))
        
        title_label = ctk.CTkLabel(header_frame, text="Item", 
                                 font=ctk.CTkFont(size=12, weight="bold"))
        title_label.pack(side="left")
        
        if self.on_remove:
            remove_button = ModernButton(header_frame, text="Remove", variant="danger", 
                                       width=80, height=24, command=self._on_remove_click)
            remove_button.pack(side="right")
        
        # Item link
        self.link_entry = ModernEntry(self, "Item Link", 
                                    "https://www.roblox.com/catalog/...",
                                    InputValidator.validate_item_link)
        self.link_entry.pack(fill="x", padx=5, pady=2)
        
        # Amount and Min Fee in row
        row_frame = ctk.CTkFrame(self, fg_color="transparent")
        row_frame.pack(fill="x", padx=5, pady=2)
        
        # Amount
        amount_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        amount_frame.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.amount_entry = ModernEntry(amount_frame, "Amount", "100",
                                      InputValidator.validate_amount)
        self.amount_entry.pack(fill="x")
        
        # Min Fee
        fee_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        fee_frame.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        self.fee_entry = ModernEntry(fee_frame, "Min Fee", "50",
                                   InputValidator.validate_min_fee)
        self.fee_entry.pack(fill="x")
        
        # Resend count
        resend_frame = ctk.CTkFrame(self, fg_color="transparent")
        resend_frame.pack(fill="x", padx=5, pady=2)
        
        resend_label = ctk.CTkLabel(resend_frame, text="Resend Count:", 
                                  font=ctk.CTkFont(size=12, weight="bold"))
        resend_label.pack(side="left", padx=(5, 10))
        
        self.resend_var = ctk.IntVar(value=1)
        resend_slider = ctk.CTkSlider(resend_frame, from_=1, to=5, number_of_steps=4,
                                    variable=self.resend_var)
        resend_slider.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.resend_label = ctk.CTkLabel(resend_frame, text="1", 
                                       font=ctk.CTkFont(size=12, weight="bold"))
        self.resend_label.pack(side="right", padx=5)
        
        # Update label when slider changes
        resend_slider.configure(command=self._update_resend_label)
    
    def _update_resend_label(self, value):
        """Update resend count label"""
        self.resend_label.configure(text=str(int(value)))
    
    def _on_remove_click(self):
        """Handle remove button click"""
        if self.on_remove:
            self.on_remove(self)
    
    def get_item_data(self) -> Dict[str, Any]:
        """Get item data from form"""
        return {
            'id': self.item_id,
            'link': self.link_entry.get().strip(),
            'amount': int(self.amount_entry.get().strip()) if self.amount_entry.get().strip().isdigit() else 0,
            'min_fee': int(self.fee_entry.get().strip()) if self.fee_entry.get().strip().isdigit() else 0,
            'resend_count': int(self.resend_var.get()),
            'status': 'pending',
            'sent_amount': 0
        }
    
    def load_item_data(self, item_data: Dict[str, Any]):
        """Load item data into form"""
        self.item_id = item_data.get('id')
        self.link_entry.set(item_data.get('link', ''))
        self.amount_entry.set(str(item_data.get('amount', '')))
        self.fee_entry.set(str(item_data.get('min_fee', '')))
        self.resend_var.set(item_data.get('resend_count', 1))
        self._update_resend_label(item_data.get('resend_count', 1))
    
    def validate(self) -> tuple[bool, List[str]]:
        """Validate item data"""
        errors = []
        
        if not self.link_entry.is_valid():
            errors.append("Invalid item link")
        
        if not self.amount_entry.is_valid():
            errors.append("Invalid amount")
        
        if not self.fee_entry.is_valid():
            errors.append("Invalid minimum fee")
        
        return len(errors) == 0, errors

class OrderForm(ctk.CTkToplevel):
    """Form for creating/editing orders"""
    
    def __init__(self, parent, order_data: Optional[Dict] = None, 
                 on_save: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.logger = Logger("OrderForm")
        self.order_data = order_data
        self.on_save = on_save
        self.is_edit_mode = order_data is not None
        
        # Form state
        self.item_widgets = []
        
        self._setup_window()
        self._setup_ui()
        
        if self.order_data:
            self.load_order_data(self.order_data)
        else:
            self.add_item()  # Start with one item
    
    def _setup_window(self):
        """Setup window properties"""
        self.title("Edit Order" if self.is_edit_mode else "New Order")
        self.geometry("800x700")
        self.resizable(True, True)
        
        # Make modal
        self.transient(self.master)
        self.grab_set()
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (800 // 2)
        y = (self.winfo_screenheight() // 2) - (700 // 2)
        self.geometry(f"800x700+{x}+{y}")
    
    def _setup_ui(self):
        """Setup form UI"""
        
        # Header
        header_frame = ctk.CTkFrame(self)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        title = "Edit Order" if self.is_edit_mode else "Create New Order"
        title_label = ctk.CTkLabel(header_frame, text=title, 
                                 font=ctk.CTkFont(size=18, weight="bold"))
        title_label.pack(pady=10)
        
        # Main content
        content_frame = ctk.CTkFrame(self)
        content_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Basic info section
        basic_frame = ctk.CTkFrame(content_frame)
        basic_frame.pack(fill="x", padx=10, pady=10)
        
        basic_label = ctk.CTkLabel(basic_frame, text="Order Information", 
                                 font=ctk.CTkFont(size=14, weight="bold"))
        basic_label.pack(anchor="w", padx=10, pady=(10, 5))
        
        # Username, Session Key, Robux Key in rows
        row1_frame = ctk.CTkFrame(basic_frame, fg_color="transparent")
        row1_frame.pack(fill="x", padx=10, pady=5)
        
        self.username_entry = ModernEntry(row1_frame, "Roblox Username", "Enter username",
                                        InputValidator.validate_username)
        self.username_entry.pack(fill="x")
        
        row2_frame = ctk.CTkFrame(basic_frame, fg_color="transparent")
        row2_frame.pack(fill="x", padx=10, pady=5)
        
        self.session_key_entry = ModernEntry(row2_frame, "Session Key", "Enter session key",
                                           InputValidator.validate_session_key)
        self.session_key_entry.pack(fill="x")
        
        row3_frame = ctk.CTkFrame(basic_frame, fg_color="transparent")
        row3_frame.pack(fill="x", padx=10, pady=(5, 10))
        
        self.robux_key_entry = ModernEntry(row3_frame, "Robux Key", "Enter robux key",
                                         InputValidator.validate_robux_key)
        self.robux_key_entry.pack(fill="x")
        
        # Priority setting
        priority_frame = ctk.CTkFrame(basic_frame, fg_color="transparent")
        priority_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        priority_label = ctk.CTkLabel(priority_frame, text="Priority:", 
                                    font=ctk.CTkFont(size=12, weight="bold"))
        priority_label.pack(side="left", padx=(5, 10))
        
        self.priority_var = ctk.IntVar(value=1)
        priority_slider = ctk.CTkSlider(priority_frame, from_=1, to=10, number_of_steps=9,
                                      variable=self.priority_var)
        priority_slider.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.priority_label = ctk.CTkLabel(priority_frame, text="1", 
                                         font=ctk.CTkFont(size=12, weight="bold"))
        self.priority_label.pack(side="right", padx=5)
        
        priority_slider.configure(command=self._update_priority_label)
        
        # Items section
        items_frame = ctk.CTkFrame(content_frame)
        items_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Items header
        items_header = ctk.CTkFrame(items_frame)
        items_header.pack(fill="x", padx=10, pady=10)
        
        items_label = ctk.CTkLabel(items_header, text="Items", 
                                 font=ctk.CTkFont(size=14, weight="bold"))
        items_label.pack(side="left")
        
        add_item_button = ModernButton(items_header, text="Add Item", variant="success",
                                     width=100, command=self.add_item)
        add_item_button.pack(side="right")
        
        # Scrollable items container
        self.items_container = ScrollableFrame(items_frame)
        self.items_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Action buttons
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        # Validation summary
        self.validation_label = ctk.CTkLabel(button_frame, text="", 
                                           font=ctk.CTkFont(size=10))
        self.validation_label.pack(pady=(5, 0))
        
        # Buttons
        buttons_row = ctk.CTkFrame(button_frame, fg_color="transparent")
        buttons_row.pack(pady=10)
        
        cancel_button = ModernButton(buttons_row, text="Cancel", variant="secondary",
                                   width=100, command=self.destroy)
        cancel_button.pack(side="left", padx=(0, 10))
        
        if self.is_edit_mode:
            save_text = "Update Order"
        else:
            save_text = "Create Order"
        
        save_button = ModernButton(buttons_row, text=save_text, variant="primary",
                                 width=120, command=self.save_order)
        save_button.pack(side="left")
        
        # Validate on changes
        self.bind("<KeyRelease>", lambda e: self.after(100, self.validate_form))
    
    def _update_priority_label(self, value):
        """Update priority label"""
        self.priority_label.configure(text=str(int(value)))
    
    def add_item(self):
        """Add new item widget"""
        item_widget = ItemWidget(self.items_container, on_remove=self.remove_item)
        item_widget.pack(fill="x", padx=5, pady=5)
        self.item_widgets.append(item_widget)
        
        # Scroll to new item
        self.items_container.update_idletasks()
        self.items_container._parent_canvas.yview_moveto(1.0)
    
    def remove_item(self, item_widget: ItemWidget):
        """Remove item widget"""
        if len(self.item_widgets) <= 1:
            ConfirmDialog.show_warning("Cannot Remove", "Order must have at least one item")
            return
        
        if ConfirmDialog.ask_yes_no("Remove Item", "Are you sure you want to remove this item?"):
            item_widget.destroy()
            self.item_widgets.remove(item_widget)
            self.validate_form()
    
    def load_order_data(self, order_data: Dict[str, Any]):
        """Load order data into form"""
        self.username_entry.set(order_data.get('username', ''))
        self.session_key_entry.set(order_data.get('session_key', ''))
        self.robux_key_entry.set(order_data.get('robux_key', ''))
        self.priority_var.set(order_data.get('priority', 1))
        self._update_priority_label(order_data.get('priority', 1))
        
        # Clear existing items
        for widget in self.item_widgets:
            widget.destroy()
        self.item_widgets.clear()
        
        # Load items
        items = order_data.get('items', [])
        if not items:
            self.add_item()  # Add empty item if none exist
        else:
            for item_data in items:
                item_widget = ItemWidget(self.items_container, item_data, self.remove_item)
                item_widget.pack(fill="x", padx=5, pady=5)
                self.item_widgets.append(item_widget)
    
    def validate_form(self) -> tuple[bool, List[str]]:
        """Validate entire form"""
        errors = []
        
        # Validate basic fields
        if not self.username_entry.is_valid():
            errors.append("Invalid username")
        
        if not self.session_key_entry.is_valid():
            errors.append("Invalid session key")
        
        if not self.robux_key_entry.is_valid():
            errors.append("Invalid robux key")
        
        # Validate items
        if not self.item_widgets:
            errors.append("At least one item is required")
        
        item_errors = []
        for i, item_widget in enumerate(self.item_widgets):
            is_valid, item_error_list = item_widget.validate()
            if not is_valid:
                for error in item_error_list:
                    item_errors.append(f"Item {i+1}: {error}")
        
        errors.extend(item_errors)
        
        # Check for duplicate item links
        links = [widget.link_entry.get().strip().lower() for widget in self.item_widgets 
                if widget.link_entry.get().strip()]
        
        if len(links) != len(set(links)):
            errors.append("Duplicate item links found")
        
        # Update validation display
        is_valid = len(errors) == 0
        if errors:
            error_text = "Errors: " + "; ".join(errors[:3])
            if len(errors) > 3:
                error_text += f" (+{len(errors)-3} more)"
            self.validation_label.configure(text=error_text, text_color="#e74c3c")
        else:
            self.validation_label.configure(text="✓ Form is valid", text_color="#2ecc71")
        
        return is_valid, errors
    
    def get_order_data(self) -> Dict[str, Any]:
        """Get order data from form"""
        items = []
        for widget in self.item_widgets:
            items.append(widget.get_item_data())
        
        return {
            'id': self.order_data.get('id') if self.order_data else None,
            'username': self.username_entry.get().strip(),
            'session_key': self.session_key_entry.get().strip(),
            'robux_key': self.robux_key_entry.get().strip(),
            'priority': int(self.priority_var.get()),
            'status': self.order_data.get('status', 'waiting') if self.order_data else 'waiting',
            'sent_count': self.order_data.get('sent_count', 0) if self.order_data else 0,
            'items': items
        }
    
    def save_order(self):
        """Save order data"""
        is_valid, errors = self.validate_form()
        
        if not is_valid:
            error_msg = "Please fix the following errors:\n\n" + "\n".join(errors)
            ConfirmDialog.show_error("Validation Error", error_msg)
            return
        
        try:
            order_data = self.get_order_data()
            
            if self.on_save:
                success = self.on_save(order_data)
                if success:
                    self.destroy()
                else:
                    ConfirmDialog.show_error("Save Error", "Failed to save order. Please try again.")
            else:
                self.destroy()
        
        except Exception as e:
            self.logger.error(f"Error saving order: {str(e)}")
            ConfirmDialog.show_error("Save Error", f"Error saving order: {str(e)}")

class QuickAddDialog(ctk.CTkToplevel):
    """Quick dialog for adding single item orders"""
    
    def __init__(self, parent, on_save: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.on_save = on_save
        self._setup_window()
        self._setup_ui()
    
    def _setup_window(self):
        """Setup window properties"""
        self.title("Quick Add Order")
        self.geometry("500x400")
        self.resizable(False, False)
        
        # Make modal
        self.transient(self.master)
        self.grab_set()
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.winfo_screenheight() // 2) - (400 // 2)
        self.geometry(f"500x400+{x}+{y}")
    
    def _setup_ui(self):
        """Setup quick add UI"""
        
        # Header
        header_label = ctk.CTkLabel(self, text="Quick Add Order", 
                                  font=ctk.CTkFont(size=18, weight="bold"))
        header_label.pack(pady=20)
        
        # Form
        form_frame = ctk.CTkFrame(self)
        form_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Username
        self.username_entry = ModernEntry(form_frame, "Username", "Enter username",
                                        InputValidator.validate_username)
        self.username_entry.pack(fill="x", padx=10, pady=5)
        
        # Item link
        self.link_entry = ModernEntry(form_frame, "Item Link", 
                                    "https://www.roblox.com/catalog/...",
                                    InputValidator.validate_item_link)
        self.link_entry.pack(fill="x", padx=10, pady=5)
        
        # Amount and fee row
        row_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        row_frame.pack(fill="x", padx=10, pady=5)
        
        amount_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        amount_frame.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        self.amount_entry = ModernEntry(amount_frame, "Amount", "100",
                                      InputValidator.validate_amount)
        self.amount_entry.pack(fill="x")
        
        fee_frame = ctk.CTkFrame(row_frame, fg_color="transparent")
        fee_frame.pack(side="right", fill="x", expand=True, padx=(5, 0))
        
        self.fee_entry = ModernEntry(fee_frame, "Min Fee", "50",
                                   InputValidator.validate_min_fee)
        self.fee_entry.pack(fill="x")
        
        # Buttons
        button_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        button_frame.pack(fill="x", padx=10, pady=20)
        
        cancel_button = ModernButton(button_frame, text="Cancel", variant="secondary",
                                   width=100, command=self.destroy)
        cancel_button.pack(side="right", padx=(10, 0))
        
        add_button = ModernButton(button_frame, text="Add Order", variant="primary",
                                width=120, command=self.save_quick_order)
        add_button.pack(side="right")
    
    def save_quick_order(self):
        """Save quick order"""
        # Validate inputs
        username_valid = self.username_entry.is_valid()
        link_valid = self.link_entry.is_valid()
        amount_valid = self.amount_entry.is_valid()
        fee_valid = self.fee_entry.is_valid()
        
        if not all([username_valid, link_valid, amount_valid, fee_valid]):
            ConfirmDialog.show_error("Validation Error", "Please fix all validation errors")
            return
        
        # Create order data
        order_data = {
            'username': self.username_entry.get().strip(),
            'session_key': '',  # User will need to fill these later
            'robux_key': '',
            'priority': 5,  # Default priority
            'status': 'waiting',
            'sent_count': 0,
            'items': [{
                'link': self.link_entry.get().strip(),
                'amount': int(self.amount_entry.get().strip()),
                'min_fee': int(self.fee_entry.get().strip()),
                'resend_count': 1,
                'status': 'pending',
                'sent_amount': 0
            }]
        }
        
        if self.on_save:
            success = self.on_save(order_data)
            if success:
                ConfirmDialog.show_info("Success", "Quick order added! Remember to set session and robux keys.")
                self.destroy()
            else:
                ConfirmDialog.show_error("Error", "Failed to add order")
        else:
            self.destroy()