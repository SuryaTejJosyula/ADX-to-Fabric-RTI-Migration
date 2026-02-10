"""
ADX to Fabric Metadata Migration - GUI Application
Migrates tables, functions, materialized views, and policies (metadata only, no data).
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import queue
import logging
from pathlib import Path
from typing import Optional
import sys

from src.migration.orchestrator import MigrationOrchestrator
from src.utils.config import MigrationConfig


class TextHandler(logging.Handler):
    """Custom logging handler that sends logs to a queue for GUI display."""
    
    def __init__(self, queue: queue.Queue):
        super().__init__()
        self.queue = queue
    
    def emit(self, record):
        msg = self.format(record)
        self.queue.put(msg)


class MigrationApp:
    """GUI Application for ADX to Fabric migration."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ADX to Fabric Metadata Migration Tool")
        self.root.geometry("900x700")
        
        # Blue background theme
        self.bg_color = "#1E3A8A"  # Deep blue
        self.fg_color = "#FFFFFF"  # White text
        self.input_bg = "#FFFFFF"  # White input backgrounds
        self.button_color = "#3B82F6"  # Bright blue
        
        self.root.configure(bg=self.bg_color)
        
        # Queue for logging messages
        self.log_queue = queue.Queue()
        
        # Migration state
        self.is_running = False
        self.orchestrator: Optional[MigrationOrchestrator] = None
        
        self._create_widgets()
        self._setup_logging()
        
        # Start checking the log queue
        self.root.after(100, self._check_log_queue)
    
    def _create_widgets(self):
        """Create GUI widgets."""
        
        # Title
        title_frame = tk.Frame(self.root, bg=self.bg_color)
        title_frame.pack(pady=20)
        
        title_label = tk.Label(
            title_frame,
            text="ADX to Fabric Metadata Migration",
            font=("Arial", 24, "bold"),
            bg=self.bg_color,
            fg=self.fg_color
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            title_frame,
            text="Migrate metadata (tables, functions, views, policies) from Azure Data Explorer to Microsoft Fabric Eventhouse",
            font=("Arial", 10),
            bg=self.bg_color,
            fg="#93C5FD"  # Light blue
        )
        subtitle_label.pack()
        
        # Configuration frame
        config_frame = tk.Frame(self.root, bg=self.bg_color)
        config_frame.pack(padx=30, pady=10, fill="x")
        
        # Input fields
        self.entries = {}
        fields = [
            ("ADX Cluster URI", "ADX_CLUSTER_URI", "https://your-cluster.eastus.kusto.windows.net"),
            ("ADX Database", "ADX_DATABASE", "YourDatabase"),
            ("Fabric Cluster URI", "FABRIC_CLUSTER_URI", "https://your-fabric.kusto.data.microsoft.com"),
            ("Fabric Database", "FABRIC_DATABASE", "YourFabricDatabase"),
            ("Fabric Workspace ID", "FABRIC_WORKSPACE_ID", "00000000-0000-0000-0000-000000000000"),
        ]
        
        for idx, (label_text, env_var, placeholder) in enumerate(fields):
            # Label
            label = tk.Label(
                config_frame,
                text=label_text,
                font=("Arial", 11),
                bg=self.bg_color,
                fg=self.fg_color,
                anchor="w"
            )
            label.grid(row=idx, column=0, sticky="w", pady=5)
            
            # Entry
            entry = tk.Entry(
                config_frame,
                font=("Arial", 10),
                bg=self.input_bg,
                width=60
            )
            entry.grid(row=idx, column=1, sticky="ew", pady=5, padx=(10, 0))
            entry.insert(0, placeholder)
            entry.bind("<FocusIn>", lambda e, ent=entry, ph=placeholder: self._on_entry_focus_in(ent, ph))
            entry.bind("<FocusOut>", lambda e, ent=entry, ph=placeholder: self._on_entry_focus_out(ent, ph))
            entry.config(fg="gray")
            
            self.entries[env_var] = entry
        
        config_frame.columnconfigure(1, weight=1)
        
        # Buttons frame
        button_frame = tk.Frame(self.root, bg=self.bg_color)
        button_frame.pack(pady=15)
        
        self.start_button = tk.Button(
            button_frame,
            text="Start Migration",
            font=("Arial", 14, "bold"),
            bg=self.button_color,
            fg=self.fg_color,
            command=self._start_migration,
            padx=30,
            pady=10,
            cursor="hand2"
        )
        self.start_button.pack(side="left", padx=5)
        
        self.stop_button = tk.Button(
            button_frame,
            text="Stop",
            font=("Arial", 14, "bold"),
            bg="#EF4444",  # Red
            fg=self.fg_color,
            command=self._stop_migration,
            padx=30,
            pady=10,
            cursor="hand2",
            state="disabled"
        )
        self.stop_button.pack(side="left", padx=5)
        
        # Log output frame
        log_frame = tk.Frame(self.root, bg=self.bg_color)
        log_frame.pack(padx=30, pady=10, fill="both", expand=True)
        
        log_label = tk.Label(
            log_frame,
            text="Metadata Migration Progress & Logs",
            font=("Arial", 12, "bold"),
            bg=self.bg_color,
            fg=self.fg_color,
            anchor="w"
        )
        log_label.pack(anchor="w", pady=(0, 5))
        
        # Scrolled text widget for logs
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            font=("Consolas", 9),
            bg="#1F2937",  # Dark gray
            fg="#10B981",  # Green text
            wrap=tk.WORD,
            height=15
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.config(state="disabled")
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready to migrate metadata (tables, functions, views, policies)")
        status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("Arial", 9),
            bg="#1E40AF",  # Darker blue
            fg=self.fg_color,
            anchor="w",
            padx=10,
            pady=5
        )
        status_bar.pack(side="bottom", fill="x")
    
    def _on_entry_focus_in(self, entry: tk.Entry, placeholder: str):
        """Handle entry focus in - clear placeholder."""
        if entry.get() == placeholder:
            entry.delete(0, tk.END)
            entry.config(fg="black")
    
    def _on_entry_focus_out(self, entry: tk.Entry, placeholder: str):
        """Handle entry focus out - restore placeholder if empty."""
        if not entry.get():
            entry.insert(0, placeholder)
            entry.config(fg="gray")
    
    def _setup_logging(self):
        """Setup logging to redirect to GUI."""
        # Create handler that sends logs to queue
        text_handler = TextHandler(self.log_queue)
        text_handler.setLevel(logging.INFO)
        
        # Format
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        text_handler.setFormatter(formatter)
        
        # Add to root logger
        root_logger = logging.getLogger()
        root_logger.addHandler(text_handler)
    
    def _check_log_queue(self):
        """Check the log queue and update the text widget."""
        while True:
            try:
                message = self.log_queue.get_nowait()
                self._append_log(message)
            except queue.Empty:
                break
        
        # Schedule next check
        self.root.after(100, self._check_log_queue)
    
    def _append_log(self, message: str):
        """Append a log message to the text widget."""
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
    
    def _validate_inputs(self) -> bool:
        """Validate that all required fields are filled."""
        for env_var, entry in self.entries.items():
            value = entry.get()
            # Check if it's still placeholder or empty
            if not value or value.startswith("https://your-") or value.startswith("Your") or value.startswith("00000000-"):
                messagebox.showerror(
                    "Input Required",
                    f"Please enter a valid value for {env_var.replace('_', ' ')}"
                )
                return False
        return True
    
    def _start_migration(self):
        """Start the migration process."""
        if not self._validate_inputs():
            return
        
        # Update UI state
        self.is_running = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.status_var.set("Metadata migration in progress...")
        
        # Clear log
        self.log_text.config(state="normal")
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state="disabled")
        
        # Get configuration from inputs
        config_values = {
            env_var: entry.get()
            for env_var, entry in self.entries.items()
        }
        
        # Run migration in a separate thread
        migration_thread = threading.Thread(
            target=self._run_migration,
            args=(config_values,),
            daemon=True
        )
        migration_thread.start()
    
    def _run_migration(self, config_values: dict):
        """Run the migration (executed in a separate thread)."""
        try:
            # Create config object
            config = MigrationConfig(
                adx_cluster_uri=config_values["ADX_CLUSTER_URI"],
                adx_database=config_values["ADX_DATABASE"],
                fabric_workspace_id=config_values["FABRIC_WORKSPACE_ID"],
                fabric_cluster_uri=config_values["FABRIC_CLUSTER_URI"],
                fabric_database=config_values["FABRIC_DATABASE"],
                migrate_tables=True,
                migrate_functions=True,
                migrate_materialized_views=True,
                migrate_policies=True,
                migrate_historical_data=False,  # Metadata only
                migrate_streaming_connections=False,  # Metadata only
                dry_run=False,
                log_level="INFO"
            )
            
            # Create orchestrator
            self.orchestrator = MigrationOrchestrator(config)
            
            # Run migration
            results = self.orchestrator.execute_migration()
            
            # Success
            self.root.after(0, self._migration_completed, True)
            
        except Exception as exc:
            # Error
            error_msg = f"Migration failed: {exc}"
            logging.error(error_msg)
            self.root.after(0, self._migration_completed, False)
    
    def _migration_completed(self, success: bool):
        """Handle migration completion (called from main thread)."""
        self.is_running = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        
        if success:
            self.status_var.set("Metadata migration completed successfully!")
            messagebox.showinfo("Success", "Metadata migration completed successfully!")
        else:
            self.status_var.set("Metadata migration failed. Check logs for details.")
            messagebox.showerror("Error", "Metadata migration failed. Please check the logs for details.")
    
    def _stop_migration(self):
        """Stop the migration process."""
        if messagebox.askyesno("Confirm", "Are you sure you want to stop the metadata migration?"):
            self.is_running = False
            self.start_button.config(state="normal")
            self.stop_button.config(state="disabled")
            self.status_var.set("Metadata migration stopped by user")
            self._append_log("Metadata migration stopped by user")


def main():
    """Main entry point for the GUI application - metadata migration only."""
    root = tk.Tk()
    app = MigrationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
