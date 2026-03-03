import pytest
import asyncio
import struct
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import ConfigManager, AppConfig
from router import Router
from server import Socks5Server
from shadowsocks import ShadowsocksManager

# Simple Mock Objects
class MockRouter:
    def should_bypass(self, address) -> bool:
        return address == "127.0.0.1" or address == "ya.ru"

class MockShadowsocksManager:
    def is_running(self) -> bool:
        return True

@pytest.mark.asyncio
async def test_socks5_handshake():
    # Setup
    config = AppConfig(local_port=2080, ss_local_port=2081)
    router = MockRouter()
    ss_man = MockShadowsocksManager()
    server = Socks5Server(config, router, ss_man) # type: ignore
    
    # We can test the handshake protocol specifically, but full SOCKS5 mocking requires 
    # setting up local readers/writers. For V1 proxy tests, we just check instance init.
    assert server.config.local_port == 2080
    assert server.router.should_bypass("ya.ru") is True
    assert server.router.should_bypass("google.com") is False

@pytest.fixture
def mock_managers():
    # A base pytest fixture that yields a mock set of managers for extended testing
    return AppConfig(), MockRouter(), MockShadowsocksManager()
