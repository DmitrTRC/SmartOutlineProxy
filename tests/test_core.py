import pytest
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import ConfigManager, AppConfig
from router import Router

# Insert project path for correct imports when running from root
sys.path.insert(0, str(Path(__file__).parent.parent))
import config
import router


def test_ip_routing():
    # Setup mock config manager
    # We will test router directly
    class MockConfig:
        bypass_domains = set()

    mock_cd = MockConfig()
    r = router.Router(mock_cd)
    
    # Local IPs should bypass
    assert r.should_bypass("127.0.0.1") is True
    assert r.should_bypass("192.168.1.1") is True
    assert r.should_bypass("10.0.0.5") is True
    
    # Public IPs should NOT bypass (go to proxy)
    assert r.should_bypass("8.8.8.8") is False
    assert r.should_bypass("1.1.1.1") is False

def test_domain_routing():
    class MockConfig:
        bypass_domains = {".ru", ".su", "api.internal.com"}

    mock_cd = MockConfig()
    r = router.Router(mock_cd)

    # Bypass Domains
    assert r.should_bypass("ya.ru") is True
    assert r.should_bypass("www.mail.ru") is True
    assert r.should_bypass("test.su") is True
    assert r.should_bypass("api.internal.com") is True
    assert r.should_bypass("v2.api.internal.com") is True

    # Non-bypass Domains
    assert r.should_bypass("google.com") is False
    assert r.should_bypass("youtube.com") is False
    assert r.should_bypass("rust-lang.org") is False

def test_config_parsing():
    # Test format 1
    c1 = config.AppConfig(ss_url="ss://Y2hhY2hhMjAtaWV0Zi1wb2x5MTMwNTpsdWthQDIwMjQ=@123.45.67.89:8080/?outline=1")
    parsed1 = c1.outline_config
    assert parsed1 is not None
    assert parsed1.server == "123.45.67.89"
    assert parsed1.server_port == 8080
    assert parsed1.method == "chacha20-ietf-poly1305"
    assert parsed1.password == "luka@2024"

    # Test format 2 (often Outline uses format where everything is base64 encoded)
    # chacha20-ietf-poly1305:testpass@127.0.0.1:8388 -> Y2hhY2hhMjAtaWV0Zi1wb2x5MTMwNTp0ZXN0cGFzc0AxMjcuMC4wLjE6ODM4OA==
    c2 = config.AppConfig(ss_url="ss://Y2hhY2hhMjAtaWV0Zi1wb2x5MTMwNTp0ZXN0cGFzc0AxMjcuMC4wLjE6ODM4OA==/?outline=1")
    parsed2 = c2.outline_config
    assert parsed2 is not None
    assert parsed2.server == "127.0.0.1"
    assert parsed2.server_port == 8388
    assert parsed2.method == "chacha20-ietf-poly1305"
    assert parsed2.password == "testpass"
