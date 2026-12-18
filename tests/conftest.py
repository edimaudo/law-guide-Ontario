from __future__ import annotations

import socket
from collections.abc import Iterator

import pytest


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture(scope="session")
def live_services() -> Iterator[dict[str, str]]:
    """Provide a loopback origin for the single Law Guide Ontario application.

    Browser requests are bridged to the actual FastAPI TestClient routes because
    the browser sandbox does not permit reliable loopback socket navigation.
    """
    yield {"main": f"http://127.0.0.1:{free_port()}"}
