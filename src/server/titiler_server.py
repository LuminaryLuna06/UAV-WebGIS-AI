"""
TiTiler Server: Background daemon or standalone dynamic XYZ map tile server.
"""

import time
import threading
from pathlib import Path
from typing import Dict, Any, Optional

import requests
import uvicorn
from titiler.application.main import app as titiler_app


class TiTilerServer:
    """Manages TiTiler FastAPI application via Uvicorn."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8000,
        log_level: str = "warning",
    ):
        self.host = host
        self.port = port
        self.log_level = log_level
        self._server: Optional[uvicorn.Server] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def is_running(self) -> bool:
        """Checks if server is responsive."""
        try:
            res = requests.get(f"{self.base_url}/healthz", timeout=1.0)
            return res.status_code == 200
        except Exception:
            try:
                res = requests.get(f"{self.base_url}/docs", timeout=1.0)
                return res.status_code == 200
            except Exception:
                return False

    def wait_until_ready(self, timeout: float = 8.0) -> bool:
        """Polls until server is responsive or timeout expires."""
        start_t = time.time()
        while time.time() - start_t < timeout:
            if self.is_running():
                return True
            time.sleep(0.3)
        return False

    def start(self, background: bool = True) -> None:
        """Starts the TiTiler server."""
        if self.is_running():
            print(f"ℹ️ TiTiler server đã đang chạy tại {self.base_url}")
            return

        config = uvicorn.Config(
            titiler_app,
            host=self.host,
            port=self.port,
            log_level=self.log_level,
        )
        self._server = uvicorn.Server(config)

        if background:
            self._thread = threading.Thread(target=self._server.run, daemon=True)
            self._thread.start()
            if self.wait_until_ready():
                print(f"🚀 TiTiler Server đang chạy ngầm tại: {self.base_url}")
            else:
                print(f"⚠️ TiTiler Server đã khởi chạy nhưng chưa sẵn sàng.")
        else:
            print(f"🚀 Khởi chạy TiTiler Server (foreground) tại: {self.base_url}")
            self._server.run()

    def stop(self) -> None:
        """Stops the running server."""
        if self._server:
            self._server.should_exit = True
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=3.0)
            print("🛑 TiTiler Server đã dừng.")

    def get_tile_url_template(self, cog_path: str) -> str:
        """Returns XYZ Tile URL template compatible with Leaflet / OpenLayers / MapLibre."""
        abs_cog = str(Path(cog_path).resolve())
        return f"{self.base_url}/cog/tiles/WebMercatorQuad/{{z}}/{{x}}/{{y}}.png?url={abs_cog}"

    def get_tilejson(self, cog_path: str) -> Dict[str, Any]:
        """Queries metadata, bounds, and tile endpoints for a given COG file."""
        abs_cog = str(Path(cog_path).resolve())
        endpoint = f"{self.base_url}/cog/tilejson.json"
        res = requests.get(endpoint, params={"url": abs_cog}, timeout=5.0)
        res.raise_for_status()
        return res.json()
