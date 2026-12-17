from __future__ import annotations

import os
import socket
from collections.abc import Iterator

import pytest

# Random loopback ports are used only by the isolated test services.
os.environ.setdefault("CLINIC_ALLOWED_ORIGIN_REGEX", r"^http://(?:127\.0\.0\.1|localhost):\d+$")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture(scope="session")
def live_services() -> Iterator[dict[str, str]]:
    """Give the browser test two distinct origins backed by the real ASGI apps.

    The browser sandbox blocks loopback sockets. Playwright network routes bridge
    its browser requests to FastAPI TestClient, which executes the actual routes,
    validation, templates, static assets and CORS middleware (not canned responses).
    """
    main_port = free_port()
    peer_port = free_port()
    while peer_port == main_port:
        peer_port = free_port()
    import os
    os.environ["CLINIC_FINDER_URL"] = f"http://127.0.0.1:{peer_port}"
    yield {
        "main": f"http://127.0.0.1:{main_port}",
        "peer": f"http://127.0.0.1:{peer_port}",
    }
