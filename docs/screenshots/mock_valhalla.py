"""Stand-in Valhalla server for the README images (test instance only): /status and /route on 127.0.0.1:8132.

It always returns the same route values. They were computed on 13 December 2026 with a real Valhalla server and
OpenStreetMap data for Utrecht Centraal -> Amersfoort Centraal (bicycle and car).
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

ROUTES = {
    "bicycle": (4509.26, 21.442),
    "auto": (2343.589, 28.228),
    "pedestrian": (19800.0, 24.9),
}


class H(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/status":
            return self._send(
                200, {"version": "3.5.1", "available_actions": ["route", "status"]}
            )
        self._send(404, {"error": "not found"})

    def do_POST(self):
        body = json.loads(
            self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}"
        )
        t, d = ROUTES.get(body.get("costing"), ROUTES["auto"])
        self._send(
            200,
            {
                "trip": {
                    "summary": {"time": t, "length": d},
                    "status": 0,
                    "units": "kilometers",
                }
            },
        )

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("127.0.0.1", 8132), H).serve_forever()
