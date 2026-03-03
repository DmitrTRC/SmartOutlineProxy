import os
import json
import base64
from urllib.parse import urlparse
from pathlib import Path
from pydantic import BaseModel, Field

# Ensure app data directory exists
APP_DATA_DIR = Path.home() / "Library" / "Application Support" / "SmartOutlineProxy"
APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

from logger import get_logger

log = get_logger("config")

class OutlineConfig(BaseModel):
    server: str
    server_port: int
    password: str
    method: str

class AppConfig(BaseModel):
    ss_url: str = Field(default="")
    local_port: int = Field(default=1080)
    ss_local_port: int = Field(default=1081)
    
    @property
    def outline_config(self) -> OutlineConfig | None:
        if not self.ss_url or not self.ss_url.startswith("ss://"):
            return None
            
        try:
            # ss://base64(method:password)@server:port/?tags
            # or ss://base64(method:password@server:port)/?tags
            parsed = urlparse(self.ss_url)
            
            # Remove fragment/query
            netloc = parsed.netloc
            if "@" in netloc:
                # Format 1: ss://base64(method:password)@server:port
                b64_part, server_part = netloc.split("@", 1)
                method_pass = base64.urlsafe_b64decode(b64_part + "===").decode('utf-8')
                method, password = method_pass.split(":", 1)
                server, port_str = server_part.split(":", 1)
                port = int(port_str)
            else:
                # Format 2: ss://base64(method:password@server:port)
                decoded = base64.urlsafe_b64decode(netloc + "===").decode('utf-8')
                method_pass, server_part = decoded.split("@", 1)
                method, password = method_pass.split(":", 1)
                server, port_str = server_part.split(":", 1)
                port = int(port_str)
                
            return OutlineConfig(
                server=server,
                server_port=port,
                password=password,
                method=method
            )
        except Exception as e:
            log.error(f"[red]Error parsing ss:// URL:[/red] {e}")
            return None

class ConfigManager:
    def __init__(self, config_filename: str = "config.json", bypass_filename: str = "bypass.txt"):
        self.config_path = APP_DATA_DIR / config_filename
        self.bypass_path = APP_DATA_DIR / bypass_filename
        
        # Create default bypass.txt if it doesn't exist
        if not self.bypass_path.exists():
            with open(self.bypass_path, "w", encoding="utf-8") as f:
                f.write("# Default Bypass list\n.ru\n.su\n.рф\n")
                
        self.config = self.load_config()
        self.bypass_domains = self.load_bypass_domains()

    def load_config(self) -> AppConfig:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return AppConfig(**data)
            except Exception as e:
                log.error(f"[red]Error loading config.json:[/red] {e}")
        return AppConfig()

    def save_config(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            f.write(self.config.model_dump_json(indent=4))

    def load_bypass_domains(self) -> set[str]:
        domains = set()
        if self.bypass_path.exists():
            try:
                with open(self.bypass_path, "r", encoding="utf-8") as f:
                    for line in f:
                        domain = line.strip()
                        if domain and not domain.startswith("#"):
                            domains.add(domain)
            except Exception as e:
                log.error(f"[red]Error loading bypass.txt:[/red] {e}")
        return domains
        
    def save_bypass_domains(self, domains: list[str]):
        self.bypass_domains = set(domains)
        with open(self.bypass_path, "w", encoding="utf-8") as f:
            for d in sorted(self.bypass_domains):
                f.write(f"{d}\n")
