import asyncio
import subprocess
from config import AppConfig

class ShadowsocksManager:
    def __init__(self, config: AppConfig):
        self.config = config
        self.process: asyncio.subprocess.Process | None = None

    async def start(self) -> bool:
        """Starts the ss-local process."""
        if self.process and self.process.returncode is None:
            print("ss-local is already running.")
            return True

        outline_config = self.config.outline_config
        if not outline_config:
            print("Invalid or missing Shadowsocks configuration.")
            return False

        # Build the command for ss-local
        cmd = [
            "ss-local",
            "-s", outline_config.server,
            "-p", str(outline_config.server_port),
            "-m", outline_config.method,
            "-k", outline_config.password,
            "-l", str(self.config.ss_local_port),
            "-b", "127.0.0.1",
            "--fast-open",
            "-U" # Enable UDP relay
        ]
        
        try:
            # We use asyncio.create_subprocess_exec to run it non-blocking
            self.process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.DEVNULL, # Can be redirect to a log file later
                stderr=subprocess.PIPE
            )
            print(f"Started ss-local on port {self.config.ss_local_port}")
            
            # Start a background task to monitor stderr for errors
            asyncio.create_task(self._monitor_process())
            return True
            
        except FileNotFoundError:
            print("ss-local executable not found. Please install shadowsocks-rust (e.g. brew install shadowsocks-rust)")
            return False
        except Exception as e:
            print(f"Failed to start ss-local: {e}")
            return False

    async def _monitor_process(self):
        if not self.process or not self.process.stderr:
            return
            
        while True:
            line = await self.process.stderr.readline()
            if not line:
                break
            # print(f"[ss-local error]: {line.decode().strip()}")
            
        await self.process.wait()
        print(f"ss-local process exited with code {self.process.returncode}")

    async def stop(self):
        """Stops the ss-local process."""
        if self.process and self.process.returncode is None:
            self.process.terminate()
            try:
                # Wait for graceful shutdown
                await asyncio.wait_for(self.process.wait(), timeout=2.0)
            except asyncio.TimeoutError:
                self.process.kill()
                await self.process.wait()
            print("Stopped ss-local.")
        self.process = None

    def is_running(self) -> bool:
        return self.process is not None and self.process.returncode is None
