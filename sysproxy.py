import subprocess
from logger import get_logger

log = get_logger("sysproxy")

def set_mac_proxy(port: int, enabled: bool):
    """
    Sets the SOCKS proxy on macOS using networksetup.
    We try to set it for the active network interface (e.g. Wi-Fi).
    """
    try:
        # Get active network interface (basic heuristic)
        out = subprocess.check_output(["networksetup", "-listnetworkserviceorder"]).decode()
        # Find Wi-Fi or Ethernet
        service = "Wi-Fi"
        if "Ethernet" in out:
            service = "Ethernet"
            
        if enabled:
            subprocess.run(["networksetup", "-setsocksfirewallproxy", service, "127.0.0.1", str(port)], check=True)
            subprocess.run(["networksetup", "-setsocksfirewallproxystate", service, "on"], check=True)
            log.info(f"[green]macOS System Proxy enabled on 127.0.0.1:{port} for {service}[/green]")
        else:
            subprocess.run(["networksetup", "-setsocksfirewallproxystate", service, "off"], check=True)
            log.info(f"[yellow]macOS System Proxy disabled for {service}[/yellow]")
    except Exception as e:
        log.error(f"[red]Failed to toggle macOS system proxy:[/red] {e}")
