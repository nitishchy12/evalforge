"""Loopback servers use per-test credentials, databases and OS-assigned ports."""

import secrets
import socket
import threading
import time
from contextlib import contextmanager

import httpx
import pytest
import uvicorn

from app.api import make_app
from app.storage import database


@pytest.fixture
def owner_token():
    return secrets.token_urlsafe(40)


@pytest.fixture
def app_server():
    @contextmanager
    def serve(app, token=None):
        server = uvicorn.Server(uvicorn.Config(app, log_level="critical"))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            address = f"http://127.0.0.1:{sock.getsockname()[1]}"
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            thread.start()
            try:
                deadline = time.monotonic() + 10
                while not server.started and time.monotonic() < deadline and thread.is_alive():
                    time.sleep(0.02)
                assert server.started
                headers = {"Authorization": f"Bearer {token}"} if token else {}
                with httpx.Client(
                    base_url=address, headers=headers, timeout=15, trust_env=False
                ) as c:
                    yield c
            finally:
                server.should_exit = True
                thread.join(timeout=10)
                assert not thread.is_alive()

    return serve


@pytest.fixture
def api(tmp_path, app_server, owner_token):
    engine = database(f"sqlite:///{tmp_path / 'experiments.db'}")
    try:
        with app_server(make_app(engine, access_token=owner_token), owner_token) as client:
            yield client, engine
    finally:
        engine.dispose()
