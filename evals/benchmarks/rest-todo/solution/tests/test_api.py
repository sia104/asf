"""Public acceptance tests: start the real server and call it over HTTP."""

import http.client
import json
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app.py"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class Api(unittest.TestCase):
    def setUp(self) -> None:
        self.port = free_port()
        self.server = subprocess.Popen(
            (sys.executable, str(APP), "--port", str(self.port))
        )
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", self.port), timeout=1).close()
                break
            except OSError:
                time.sleep(0.05)

    def tearDown(self) -> None:
        self.server.terminate()
        self.server.wait(timeout=10)

    def call(self, method: str, path: str, body: object = None) -> tuple[int, object]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        data = json.dumps(body) if body is not None else None
        connection.request(method, path, body=data)
        response = connection.getresponse()
        status, text = response.status, response.read()
        connection.close()
        return status, json.loads(text)

    def test_health(self) -> None:
        """REQ-1, REQ-5."""
        self.assertEqual(self.call("GET", "/health"), (200, {"status": "ok"}))

    def test_create_and_list(self) -> None:
        """REQ-2, REQ-3."""
        status, todo = self.call("POST", "/todos", {"title": "read"})
        self.assertEqual(
            (status, todo), (201, {"id": 1, "title": "read", "done": False})
        )
        self.assertEqual(self.call("GET", "/todos"), (200, [todo]))

    def test_title_required(self) -> None:
        """REQ-4."""
        self.assertEqual(self.call("POST", "/todos", {"title": ""})[0], 400)


if __name__ == "__main__":
    unittest.main()
