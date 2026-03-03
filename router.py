import ipaddress
from config import ConfigManager
from logger import get_logger

log = get_logger("router")

class Router:
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        
        # Default local/private IP ranges
        self.local_networks = [
            ipaddress.ip_network('10.0.0.0/8'),
            ipaddress.ip_network('172.16.0.0/12'),
            ipaddress.ip_network('192.168.0.0/16'),
            ipaddress.ip_network('127.0.0.0/8'),
            ipaddress.ip_network('169.254.0.0/16'), # Link-local
        ]

    def should_bypass(self, hostname: str) -> bool:
        """
        Determines if a given hostname (domain or IP) should bypass the proxy.
        Returns:
            bool: True if it should go DIRECT, False if it should go through PROXY.
        """
        # 1. Check if hostname is an IP address and in local networks
        try:
            ip_obj = ipaddress.ip_address(hostname)
            for network in self.local_networks:
                if ip_obj in network:
                    return True
        except ValueError:
            pass # Not an IP address, proceed to domain checking
            
        # 2. Check bypass domains
        hostname_lower = hostname.lower()
        for bypass_domain in self.config_manager.bypass_domains:
            # e.g. if bypass_domain is ".ru" and hostname is "ya.ru" 
            # or bypass_domain is "example.com" and hostname is "api.example.com"
            if hostname_lower == bypass_domain or hostname_lower.endswith("." + bypass_domain.lstrip(".")):
                 return True
                 
        # By default, everything else goes through proxy
        return False
