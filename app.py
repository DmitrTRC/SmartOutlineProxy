import asyncio
import threading
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from config import ConfigManager
from router import Router
from shadowsocks import ShadowsocksManager
from server import Socks5Server
from sysproxy import set_mac_proxy
from logger import get_logger

log = get_logger("app")

class AppWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Subsystems Setup ---
        self.config_manager = ConfigManager()
        self.router = Router(self.config_manager)
        self.ss_manager = ShadowsocksManager(self.config_manager.config)
        self.proxy_server = Socks5Server(self.config_manager.config, self.router, self.ss_manager)
        
        self.is_running = False
        self.loop: asyncio.AbstractEventLoop | None = None
        self.loop_thread: threading.Thread | None = None

        # --- Window Setup ---
        self.title("Smart Outline Proxy")
        self.geometry("400x450")
        self.resizable(False, False)
        
        # --- UI Elements ---
        # Title
        self.label_title = ctk.CTkLabel(self, text="Smart Outline Proxy", font=ctk.CTkFont(size=20, weight="bold"))
        self.label_title.pack(pady=(20, 10))
        
        # Status
        self.label_status = ctk.CTkLabel(self, text="Status: OFF", text_color="red")
        self.label_status.pack(pady=5)
        
        # SS URL Input
        self.label_url = ctk.CTkLabel(self, text="ss:// URL:")
        self.label_url.pack(pady=(10, 0), padx=20, anchor="w")
        
        self.entry_url = ctk.CTkEntry(self, width=360)
        self.entry_url.pack(pady=5, padx=20)
        if self.config_manager.config.ss_url:
            self.entry_url.insert(0, self.config_manager.config.ss_url)
            
        # Ports Layout
        self.frame_ports = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_ports.pack(pady=10, padx=20, fill="x")
        
        self.label_local_port = ctk.CTkLabel(self.frame_ports, text="Local Port:")
        self.label_local_port.grid(row=0, column=0, padx=5, sticky="e")
        self.entry_local_port = ctk.CTkEntry(self.frame_ports, width=60)
        self.entry_local_port.grid(row=0, column=1, padx=5, sticky="w")
        self.entry_local_port.insert(0, str(self.config_manager.config.local_port))

        # Checkbox for Auto System Proxy
        self.var_system_proxy = ctk.BooleanVar(value=True)
        self.checkbox_sys_proxy = ctk.CTkCheckBox(self, text="Set macOS System Proxy automatically", variable=self.var_system_proxy)
        self.checkbox_sys_proxy.pack(pady=10, padx=20, anchor="w")

        # Save Config Button
        self.btn_save = ctk.CTkButton(self, text="Save Settings", command=self.save_settings, width=150)
        self.btn_save.pack(pady=(10, 20))
        
        # Toggle Button
        self.btn_toggle = ctk.CTkButton(self, text="START", command=self.toggle_proxy, fg_color="green", hover_color="darkgreen")
        self.btn_toggle.pack(pady=10)
        
        # On Close handler
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def save_settings(self):
        new_url = self.entry_url.get().strip()
        if not new_url.startswith("ss://"):
            messagebox.showerror("Error", "Invalid ss:// URL")
            return
            
        try:
            port = int(self.entry_local_port.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Port must be an integer")
            return

        self.config_manager.config.ss_url = new_url
        self.config_manager.config.local_port = port
        self.config_manager.save_config()
        
        # Re-initialize to pickup changes (but only if off)
        if not self.is_running:
             self.router = Router(self.config_manager)
             self.ss_manager = ShadowsocksManager(self.config_manager.config)
             self.proxy_server = Socks5Server(self.config_manager.config, self.router, self.ss_manager)
             
        log.info("[green]Settings saved successfully.[/green]")
        messagebox.showinfo("Success", "Settings saved!")

    def start_asyncio_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        # Run startup tasks
        # If startup fails, it will return early and we should reset UI
        self.loop.run_until_complete(self.start_services())
        
        if self.is_running:
            # Keep loop running forever to handle connections
            self.loop.run_forever()
            
            # Cleanup only if we actually started
            self.loop.run_until_complete(self.stop_services())
            
        self.loop.close()
        self.loop = None
        self.after(0, self._update_ui_on_stop)

    async def start_services(self):
        # 1. Start sslocal
        success = await self.ss_manager.start()
        if not success:
            self.after(0, lambda: messagebox.showerror("Error", "Failed to start sslocal. Check configuration and ensure shadowsocks-rust is installed."))
            self.is_running = False
            return
            
        # 2. Start Python SOCKS5 server
        try:
            await self.proxy_server.start()
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", f"Failed to start proxy server: {e}"))
            await self.ss_manager.stop()
            self.is_running = False
            return
        
        # 3. Request macOS sys proxy
        if self.var_system_proxy.get():
             self.after(0, lambda: set_mac_proxy(self.config_manager.config.local_port, True))
        
        self.after(0, self._update_ui_on_start)

    async def stop_services(self):
        await self.proxy_server.stop()
        await self.ss_manager.stop()

    def _update_ui_on_start(self):
         self.btn_toggle.configure(text="STOP", fg_color="red", hover_color="darkred", state="normal")
         self.label_status.configure(text="Status: ON", text_color="green")
         self.entry_url.configure(state="disabled")
         self.entry_local_port.configure(state="disabled")
         self.btn_save.configure(state="disabled")

    def _update_ui_on_stop(self):
         self.is_running = False
         self.btn_toggle.configure(text="START", fg_color="green", hover_color="darkgreen", state="normal")
         self.label_status.configure(text="Status: OFF", text_color="red")
         self.entry_url.configure(state="normal")
         self.entry_local_port.configure(state="normal")
         self.btn_save.configure(state="normal")
         log.info("[yellow]Proxy services stopped.[/yellow]")

    def toggle_proxy(self):
        if not self.is_running:
            # Check config before starting
            if not self.config_manager.config.ss_url:
                messagebox.showerror("Error", "Please configure the ss:// URL first.")
                return

            self.is_running = True
            self.btn_toggle.configure(state="disabled", text="STARTING...")
            
            # Start in new thread
            log.info("[green]Starting proxy services...[/green]")
            self.loop_thread = threading.Thread(target=self.start_asyncio_loop, daemon=True)
            self.loop_thread.start()
            
        else:
            # Stop
            self.btn_toggle.configure(state="disabled", text="STOPPING...")
            
            if self.loop and self.loop.is_running():
                self.loop.call_soon_threadsafe(self.loop.stop)
            
            if self.var_system_proxy.get():
                 set_mac_proxy(self.config_manager.config.local_port, False)

    def on_closing(self):
        if self.is_running:
             if self.loop:
                 self.loop.call_soon_threadsafe(self.loop.stop)
             if self.var_system_proxy.get():
                 try:
                    set_mac_proxy(self.config_manager.config.local_port, False)
                 except: pass
        self.destroy()

if __name__ == "__main__":
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    app = AppWindow()
    app.mainloop()
