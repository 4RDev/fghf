"""
Reusable GUI components with modern styling
"""
import customtkinter as ctk
from typing import Callable, Optional, Any, Dict, List
import tkinter as tk
from tkinter import messagebox

# Set appearance mode and color theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ModernButton(ctk.CTkButton):
    """Enhanced button with hover effects and styling"""
    
    def __init__(self, parent, text: str, command: Optional[Callable] = None, 
                 variant: str = "primary", **kwargs):
        
        # Color schemes for different variants
        color_schemes = {
            "primary": {
                "fg_color": ("#1f538d", "#14375e"),
                "hover_color": ("#14375e", "#1f538d"),
                "text_color": ("white", "white")
            },
            "success": {
                "fg_color": ("#2ecc71", "#27ae60"),
                "hover_color": ("#27ae60", "#2ecc71"),
                "text_color": ("white", "white")
            },
            "danger": {
                "fg_color": ("#e74c3c", "#c0392b"),
                "hover_color": ("#c0392b", "#e74c3c"),
                "text_color": ("white", "white")
            },
            "warning": {
                "fg_color": ("#f39c12", "#e67e22"),
                "hover_color": ("#e67e22", "#f39c12"),
                "text_color": ("white", "white")
            },
            "secondary": {
                "fg_color": ("#95a5a6", "#7f8c8d"),
                "hover_color": ("#7f8c8d", "#95a5a6"),
                "text_color": ("white", "white")
            }
        }
        
        scheme = color_schemes.get(variant, color_schemes["primary"])
        
        super().__init__(
            parent,
            text=text,
            command=command,
            **scheme,
            **kwargs
        )

class StatusIndicator(ctk.CTkFrame):
    """Status indicator with colored dot and text"""
    
    def __init__(self, parent, text: str = "Status", **kwargs):
        super().__init__(parent, **kwargs)
        
        self.status_colors = {
            "online": "#2ecc71",
            "offline": "#e74c3c",
            "warning": "#f39c12",
            "info": "#3498db"
        }
        
        # Status dot (using a small label with colored background)
        self.dot_frame = ctk.CTkFrame(self, width=12, height=12, corner_radius=6)
        self.dot_frame.pack(side="left", padx=(0, 8), pady=5)
        
        # Status text
        self.status_label = ctk.CTkLabel(self, text=text)
        self.status_label.pack(side="left", pady=5)
        
        self.set_status("offline")
    
    def set_status(self, status: str, text: Optional[str] = None):
        """Update status indicator"""
        color = self.status_colors.get(status, self.status_colors["offline"])
        self.dot_frame.configure(fg_color=color)
        
        if text:
            self.status_label.configure(text=text)

class ProgressCard(ctk.CTkFrame):
    """Card showing progress with title, current value, and progress bar"""
    
    def __init__(self, parent, title: str, max_value: int = 100, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.max_value = max_value
        
        # Title
        self.title_label = ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=14, weight="bold"))
        self.title_label.pack(pady=(10, 5))
        
        # Current value display
        self.value_label = ctk.CTkLabel(self, text="0", font=ctk.CTkFont(size=24, weight="bold"))
        self.value_label.pack(pady=(0, 5))
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.pack(fill="x", padx=10, pady=(0, 10))
        self.progress_bar.set(0)
        
        # Percentage label
        self.percentage_label = ctk.CTkLabel(self, text="0%", font=ctk.CTkFont(size=12))
        self.percentage_label.pack(pady=(0, 10))
    
    def update_progress(self, current_value: int, display_text: Optional[str] = None):
        """Update progress display"""
        progress = min(current_value / self.max_value, 1.0)
        percentage = int(progress * 100)
        
        self.progress_bar.set(progress)
        self.value_label.configure(text=display_text or str(current_value))
        self.percentage_label.configure(text=f"{percentage}%")

class ModernEntry(ctk.CTkFrame):
    """Enhanced entry widget with label and validation"""
    
    def __init__(self, parent, label: str, placeholder: str = "", 
                 validate_func: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        
        self.validate_func = validate_func
        
        # Label
        self.label = ctk.CTkLabel(self, text=label, font=ctk.CTkFont(size=12, weight="bold"))
        self.label.pack(anchor="w", padx=5, pady=(5, 2))
        
        # Entry
        self.entry = ctk.CTkEntry(self, placeholder_text=placeholder)
        self.entry.pack(fill="x", padx=5, pady=(0, 5))
        
        # Validation label (initially hidden)
        self.validation_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=10))
        
        # Bind validation
        if validate_func:
            self.entry.bind("<KeyRelease>", self._on_change)
    
    def _on_change(self, event=None):
        """Handle text change and validate"""
        if self.validate_func:
            is_valid, message = self.validate_func(self.get())
            
            if is_valid:
                self.entry.configure(border_color=("#979DA2", "#565B5E"))
                self.validation_label.pack_forget()
            else:
                self.entry.configure(border_color="#e74c3c")
                self.validation_label.configure(text=message, text_color="#e74c3c")
                self.validation_label.pack(anchor="w", padx=5, pady=(0, 5))
    
    def get(self) -> str:
        """Get entry value"""
        return self.entry.get()
    
    def set(self, value: str):
        """Set entry value"""
        self.entry.delete(0, tk.END)
        self.entry.insert(0, value)
    
    def is_valid(self) -> bool:
        """Check if current value is valid"""
        if not self.validate_func:
            return True
        
        is_valid, _ = self.validate_func(self.get())
        return is_valid

class ScrollableFrame(ctk.CTkScrollableFrame):
    """Enhanced scrollable frame with better styling"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        # Configure scrollbar appearance
        self._scrollbar.configure(
            button_color=("#979DA2", "#565B5E"),
            button_hover_color=("#6B6E70", "#343638")
        )

class InfoCard(ctk.CTkFrame):
    """Information card with icon, title, and description"""
    
    def __init__(self, parent, title: str, value: str = "", icon: str = "ℹ️", **kwargs):
        super().__init__(parent, **kwargs)
        
        # Main container
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Icon and title row
        header_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 5))
        
        self.icon_label = ctk.CTkLabel(header_frame, text=icon, font=ctk.CTkFont(size=16))
        self.icon_label.pack(side="left", padx=(0, 8))
        
        self.title_label = ctk.CTkLabel(header_frame, text=title, font=ctk.CTkFont(size=12, weight="bold"))
        self.title_label.pack(side="left")
        
        # Value
        self.value_label = ctk.CTkLabel(main_frame, text=value, font=ctk.CTkFont(size=18, weight="bold"))
        self.value_label.pack(anchor="w")
    
    def update_value(self, value: str, color: Optional[str] = None):
        """Update the value display"""
        self.value_label.configure(text=value)
        if color:
            self.value_label.configure(text_color=color)

class ConfirmDialog:
    """Modern confirmation dialog"""
    
    @staticmethod
    def ask_yes_no(title: str, message: str) -> bool:
        """Show yes/no confirmation dialog"""
        return messagebox.askyesno(title, message)
    
    @staticmethod
    def show_info(title: str, message: str):
        """Show information dialog"""
        messagebox.showinfo(title, message)
    
    @staticmethod
    def show_error(title: str, message: str):
        """Show error dialog"""
        messagebox.showerror(title, message)
    
    @staticmethod
    def show_warning(title: str, message: str):
        """Show warning dialog"""
        messagebox.showwarning(title, message)

class TabView(ctk.CTkTabview):
    """Enhanced tab view with modern styling"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        # Configure tab appearance
        self.configure(
            segmented_button_fg_color=("#979DA2", "#565B5E"),
            segmented_button_selected_color=("#1f538d", "#14375e"),
            segmented_button_selected_hover_color=("#14375e", "#1f538d")
        )

class ModernTreeview(ctk.CTkFrame):
    """Modern treeview replacement using CTk components"""
    
    def __init__(self, parent, columns: List[str], **kwargs):
        super().__init__(parent, **kwargs)
        
        self.columns = columns
        self.items = []
        self.selected_item = None
        self.on_select_callback = None
        
        # Header
        self.header_frame = ctk.CTkFrame(self)
        self.header_frame.pack(fill="x", padx=2, pady=(2, 0))
        
        self.header_labels = []
        for col in columns:
            label = ctk.CTkLabel(self.header_frame, text=col, font=ctk.CTkFont(weight="bold"))
            label.pack(side="left", expand=True, fill="x", padx=1)
            self.header_labels.append(label)
        
        # Scrollable content
        self.content_frame = ScrollableFrame(self)
        self.content_frame.pack(fill="both", expand=True, padx=2, pady=(0, 2))
        
        self.item_frames = []
    
    def insert_item(self, values: List[str], item_id: Any = None):
        """Insert new item"""
        item_data = {
            'id': item_id or len(self.items),
            'values': values,
            'frame': None
        }
        
        # Create item frame
        item_frame = ctk.CTkFrame(self.content_frame)
        item_frame.pack(fill="x", pady=1)
        
        # Add click binding
        item_frame.bind("<Button-1>", lambda e, item=item_data: self._on_item_click(item))
        
        # Create value labels
        for i, value in enumerate(values):
            label = ctk.CTkLabel(item_frame, text=str(value))
            label.pack(side="left", expand=True, fill="x", padx=1, pady=2)
            label.bind("<Button-1>", lambda e, item=item_data: self._on_item_click(item))
        
        item_data['frame'] = item_frame
        self.items.append(item_data)
        self.item_frames.append(item_frame)
    
    def clear_items(self):
        """Clear all items"""
        for frame in self.item_frames:
            frame.destroy()
        
        self.items.clear()
        self.item_frames.clear()
        self.selected_item = None
    
    def _on_item_click(self, item):
        """Handle item click"""
        # Update selection appearance
        if self.selected_item:
            self.selected_item['frame'].configure(fg_color=("#979DA2", "#565B5E"))
        
        self.selected_item = item
        item['frame'].configure(fg_color=("#1f538d", "#14375e"))
        
        # Call callback
        if self.on_select_callback:
            self.on_select_callback(item)
    
    def get_selected(self):
        """Get selected item"""
        return self.selected_item
    
    def set_select_callback(self, callback: Callable):
        """Set selection callback"""
        self.on_select_callback = callback