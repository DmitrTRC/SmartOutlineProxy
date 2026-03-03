import subprocess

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
            print(f"macOS System Proxy enabled on 127.0.0.1:{port} for {service}")
        else:
            subprocess.run(["networksetup", "-setsocksfirewallproxystate", service, "off"], check=True)
            print(f"macOS System Proxy disabled for {service}")
    except Exception as e:
        print(f"Failed to toggle macOS system proxy: {e}")
