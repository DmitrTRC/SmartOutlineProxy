import asyncio
import subprocess
import shutil
from config import AppConfig
from logger import get_logger

log = get_logger("shadowsocks")

class ShadowsocksManager:
    def __init__(self, config: AppConfig):
        self.config = config
        self.process: asyncio.subprocess.Process | None = None

    async def start(self) -> bool:
        """Starts the sslocal process."""
        if self.process and self.process.returncode is None:
            log.warning("[yellow]sslocal is already running.[/yellow]")
            return True

        outline_config = self.config.outline_config
        if not outline_config:
            log.error("[red]Invalid or missing Shadowsocks configuration.[/red]")
            return False

        # Build the command for sslocal (Homebrew uses 'sslocal')
        executable = shutil.which("sslocal") or "sslocal"
        
        cmd = [
            executable,
            "-s", f"{outline_config.server}:{outline_config.server_port}",
            "-m", outline_config.method,
            "-k", outline_config.password,
            "-b", f"127.0.0.1:{self.config.ss_local_port}",
            "--tcp-fast-open",
            "-U" # Enable UDP relay
        ]
        
        try:
            # We use asyncio.create_subprocess_exec to run it non-blocking
            self.process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.DEVNULL, # Can be redirect to a log file later
                stderr=subprocess.PIPE
            )
            log.info(f"[green]Started sslocal on port {self.config.ss_local_port}[/green]")
            
            # Start a background task to monitor stderr for errors
            asyncio.create_task(self._monitor_process())
            return True
            
        except FileNotFoundError:
            log.error("[red]sslocal executable not found. Please install shadowsocks-rust (e.g. brew install shadowsocks-rust)[/red]")
            return False
        except Exception as e:
            log.error(f"[red]Failed to start sslocal:[/red] {e}")
            return False

    async def _monitor_process(self):
        if not self.process or not self.process.stderr:
            return
            
        while True:
            line = await self.process.stderr.readline()
            if not line:
                break
            log.debug(f"[dim]sslocal output:[/dim] {line.decode().strip()}")
            
        await self.process.wait()
        log.info(f"[yellow]sslocal process exited with code[/yellow] {self.process.returncode}")

    async def stop(self):
        """Stops the sslocal process."""
        if self.process and self.process.returncode is None:
            self.process.terminate()
            try:
                # Wait for graceful shutdown
                await asyncio.wait_for(self.process.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                self.process.kill()
                await self.process.wait()
            log.info("[yellow]Stopped sslocal.[/yellow]")
        self.process = None

    def is_running(self) -> bool:
        return self.process is not None and self.process.returncode is None
