import json
import secrets
import socket
import threading
import time
from urllib.request import ProxyHandler, build_opener

import uvicorn


class LocalServer:
    def __init__(self, app):
        self.app = app
        app.state.identity = {"instance": secrets.token_hex(16)}
        self.server = uvicorn.Server(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=0,
                access_log=False,
                log_config=None,
                proxy_headers=False,
                timeout_graceful_shutdown=8,
            )
        )
        self.socket = socket.socket()
        self.socket.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{self.socket.getsockname()[1]}"
        self.thread = threading.Thread(
            target=self.server.run, kwargs={"sockets": [self.socket]}, daemon=True
        )

    def start(self):
        self.thread.start()
        opener = build_opener(ProxyHandler({}))
        until = time.monotonic() + 15
        while self.thread.is_alive() and time.monotonic() < until:
            if self.server.started:
                try:
                    with opener.open(self.url + "/api/health", timeout=1) as response:
                        if json.load(response) == {
                            "status": "ok",
                            **self.app.state.identity,
                        }:
                            return
                except (OSError, ValueError):
                    pass
            time.sleep(0.08)
        raise RuntimeError("No se pudo verificar el servidor local")

    def stop(self):
        self.server.should_exit = True
        if self.thread.ident:
            self.thread.join(12)
        self.socket.close()
        if self.thread.is_alive():
            return False
        self.app.state.engine.dispose()
        return True
