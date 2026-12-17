from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread
import unittest

from subscription_computer import request_turn


class SubscriptionComputerTest(unittest.TestCase):
    def test_cancel_closes_the_pending_request(self):
        cancelled = Event()
        closed = Event()

        class Relay(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                cancelled.set()
                self.connection.settimeout(2)
                try:
                    if self.connection.recv(1) == b"":
                        closed.set()
                except OSError:
                    pass

        with HTTPServer(("127.0.0.1", 0), Relay) as server:
            worker = Thread(target=server.handle_request)
            worker.start()
            try:
                self.assertEqual(request_turn(f"http://127.0.0.1:{server.server_port}", {"prompt": "test", "timeout": 5}, cancelled.is_set),
                                 (None, None))
            finally:
                worker.join(timeout=3)
            self.assertTrue(closed.is_set())
