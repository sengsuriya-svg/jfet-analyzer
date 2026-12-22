"""Local Web UI server for Lab 06 FET Bias & Q-Point Analyzer."""

from __future__ import annotations

import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.fet_engine import PRESETS, solve_fet_qpoint

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def do_GET(self) -> None:
        if self.path == "/api/presets":
            payload = {k: vars(v) for k, v in PRESETS.items()}
            self._send_json(payload)
            return
        super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/solve":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or "{}")
        try:
            code = body.get("case_code", "EE02")
            preset = PRESETS.get(code)
            device = body.get("device", preset.device if preset else "jfet")
            bias = body.get("bias", preset.bias if preset else "self")
            params = body.get("params") or (dict(preset.params) if preset else {})
            result = solve_fet_qpoint(code, device, bias, params)
            self._send_json(result.to_dict())
        except ValueError as exc:
            self._send_json({"status": "INVALID_INPUT", "message": str(exc)}, status=400)

    def _send_json(self, data: dict, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Lab 06 Web UI running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
