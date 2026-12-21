
import json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BOTS, METRICS = {}, {}
CMD = {"seq": 0, "line": "idle"}
TTL = 6.0


def alive():
    now = time.time()
    return {k: v for k, v in BOTS.items() if now - v < TTL}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _out(self, body, code=200):
        b = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)

    def _bot(self):
        if "bot=" not in self.path:
            return "?"
        return self.path.split("bot=")[-1].split("&")[0]

    def do_GET(self):
        if self.path.startswith("/poll"):
            BOTS[self._bot()] = time.time()
            self._out(f"{CMD['seq']} {CMD['line']}")
        elif self.path.startswith("/stats"):
            a = alive()
            self._out(json.dumps({
                "connected": len(a),
                "bots": sorted(a),
                "cmd": CMD["line"],
                "seq": CMD["seq"],
                "metrics": {k: METRICS.get(k, "") for k in a},
            }))
        elif self.path.startswith("/ping"):
            self._out("pong")
        else:
            self._out("zku c2")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode(errors="replace") if n else ""
        if self.path.startswith("/cmd"):
            CMD["seq"] += 1
            CMD["line"] = body.strip() or "idle"
            self._out("ok")
        elif self.path.startswith("/stop"):
            CMD["seq"] += 1
            CMD["line"] = "stop"
            self._out("ok")
        elif self.path.startswith("/metric"):
            METRICS[self._bot()] = body.strip()[:160]
            self._out("ok")
        elif self.path.startswith("/gone"):
            BOTS.pop(self._bot(), None)
            METRICS.pop(self._bot(), None)
            self._out("ok")
        else:
            self._out("no", 404)


ThreadingHTTPServer(("127.0.0.1", 8080), H).serve_forever()
