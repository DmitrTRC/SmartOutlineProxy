import asyncio
import socket
import struct
from config import AppConfig
from router import Router
from shadowsocks import ShadowsocksManager
from logger import get_logger

log = get_logger("server")

class Socks5Server:
    def __init__(self, config: AppConfig, router: Router, ss_manager: ShadowsocksManager):
        self.config = config
        self.router = router
        self.ss_manager = ss_manager
        self.server: asyncio.Server | None = None

    async def start(self):
        self.server = await asyncio.start_server(
            self.handle_client,
            '127.0.0.1',
            self.config.local_port
        )
        log.info(f"[bold green]Smart SOCKS5 Proxy started on 127.0.0.1:{self.config.local_port}[/bold green]")

    async def stop(self):
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            log.info("[yellow]Smart SOCKS5 Proxy stopped.[/yellow]")

    async def handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            # 1. SOCKS5 Handshake
            version, nmethods = struct.unpack("!BB", await reader.readexactly(2))
            if version != 5:
                writer.close()
                return

            # Read methods and respond with NO AUTHENTICATION REQUIRED (0x00)
            await reader.readexactly(nmethods)
            writer.write(struct.pack("!BB", 5, 0))
            await writer.drain()

            # 2. SOCKS5 Request
            version, cmd, _, address_type = struct.unpack("!BBBB", await reader.readexactly(4))
            if cmd != 1:  # Only support CONNECT
                writer.close()
                return

            if address_type == 1:  # IPv4
                address = socket.inet_ntoa(await reader.readexactly(4))
            elif address_type == 3:  # Domain name
                domain_length = ord(await reader.readexactly(1))
                address = (await reader.readexactly(domain_length)).decode('utf-8')
            elif address_type == 4:  # IPv6
                address = socket.inet_ntop(socket.AF_INET6, await reader.readexactly(16))
            else:
                writer.close()
                return

            port = struct.unpack("!H", await reader.readexactly(2))[0]
            
            # Determine routing
            is_direct = self.router.should_bypass(address)
            
            # Debug log
            if is_direct:
                log.info(f"[cyan]DIRECT[/cyan]  {address}:{port}")
            else:
                log.info(f"[magenta]PROXY[/magenta]   {address}:{port}")

            try:
                if is_direct:
                    # Connect directly to target
                    remote_reader, remote_writer = await asyncio.open_connection(address, port)
                else:
                    # Connect to ss-local SOCKS5 port
                    if not self.ss_manager.is_running():
                        log.warning("[red]WARNING: ss-local is not running, dropping connection.[/red]")
                        writer.close()
                        return
                        
                    remote_reader, remote_writer = await asyncio.open_connection(
                        '127.0.0.1', self.config.ss_local_port
                    )
                    
                    # We need to perform SOCKS5 handshake with ss-local
                    remote_writer.write(struct.pack("!BB", 5, 0))
                    await remote_writer.drain()
                    await remote_reader.readexactly(2) # Expect 0x05 0x00
                    
                    # Forward the original request to ss-local
                    if address_type == 1:
                        addr_bytes = socket.inet_aton(address)
                        req = struct.pack("!BBBB", 5, 1, 0, 1) + addr_bytes + struct.pack("!H", port)
                    elif address_type == 3:
                        addr_bytes = address.encode('utf-8')
                        req = struct.pack("!BBBB", 5, 1, 0, 3) + struct.pack("!B", len(addr_bytes)) + addr_bytes + struct.pack("!H", port)
                    elif address_type == 4:
                         addr_bytes = socket.inet_pton(socket.AF_INET6, address)
                         req = struct.pack("!BBBB", 5, 1, 0, 4) + addr_bytes + struct.pack("!H", port)
                         
                    remote_writer.write(req)
                    await remote_writer.drain()
                    
                    # Read ss-local response
                    resp = await remote_reader.readexactly(4)
                    resp_atype = resp[3]
                    if resp_atype == 1:
                        await remote_reader.readexactly(6)
                    elif resp_atype == 3:
                        domain_len = ord(await remote_reader.readexactly(1))
                        await remote_reader.readexactly(domain_len + 2)
                    elif resp_atype == 4:
                        await remote_reader.readexactly(18)
                        
            except Exception as e:
                log.debug(f"[dim]Connection error to {address}:{port} - {e}[/dim]")
                writer.close()
                return

            # Reply success to client
            reply = struct.pack("!BBBB", 5, 0, 0, 1) + socket.inet_aton("0.0.0.0") + struct.pack("!H", 0)
            writer.write(reply)
            await writer.drain()

            # 3. Relay data
            await asyncio.gather(
                self.relay(reader, remote_writer),
                self.relay(remote_reader, writer)
            )

        except Exception as e:
            log.debug(f"[dim]Client handler error: {e}[/dim]")
        finally:
            writer.close()

    async def relay(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            while True:
                data = await reader.read(4096)
                if not data:
                    break
                writer.write(data)
                await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()
