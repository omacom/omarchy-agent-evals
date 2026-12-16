#!/usr/bin/python3
"""Expose one loopback model to an SSH tunnel without forwarding its key."""

import argparse
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path


class ModelRelay(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path != "/v1/models":
            self.send_error(404)
            return
        self.forward()

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= self.server.max_request_bytes:
            self.send_error(413)
            return
        body = self.rfile.read(length)
        try:
            request = json.loads(body)
        except ValueError:
            self.send_error(400)
            return
        if not isinstance(request, dict) or request.get("model") != self.server.model_id:
            self.send_error(400, "Model outside this relay")
            return
        self.forward(body)

    def forward(self, body=None):
        upstream = HTTPConnection("127.0.0.1", self.server.model_port, timeout=300)
        try:
            upstream.request(self.command, self.path, body, {
                "Authorization": "Bearer " + self.server.model_key,
                "Content-Type": "application/json",
            })
            response = upstream.getresponse()
            if self.command == "GET" and response.status == 200:
                document = json.load(response)
                models = [model for model in document["data"] if model["id"] == self.server.model_id]
                self.send_response(200 if models else 503)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"object": "list", "data": models}).encode())
                return
            self.send_response(response.status)
            self.send_header("Content-Type", response.headers.get("Content-Type", "application/json"))
            self.end_headers()
            while chunk := response.read1(65536):
                self.wfile.write(chunk)
        except OSError:
            self.close_connection = True
        finally:
            upstream.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("listen", type=int)
    parser.add_argument("upstream", type=int)
    parser.add_argument("model")
    parser.add_argument("--key-file", type=Path, default=Path.home() / ".config/omarchy/agent-local/key")
    parser.add_argument("--max-request-mib", type=int, default=8)
    args = parser.parse_args()
    if not 1 <= args.max_request_mib <= 64:
        parser.error("The request limit must be between 1 and 64 MiB")
    with ThreadingHTTPServer(("127.0.0.1", args.listen), ModelRelay) as server:
        server.model_port = args.upstream
        server.model_id = args.model
        server.model_key = args.key_file.read_text().strip()
        server.max_request_bytes = args.max_request_mib * 1024 * 1024
        server.serve_forever()
