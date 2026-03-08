from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def _json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._json({"ok": True, "service": "corridorkey-mock-api"})
            return

        if self.path == "/dashboard":
            self._json(
                {
                    "stats": {
                        "queuedClips": "12",
                        "framesProcessed": "148,230",
                        "averageFrameTime": "38 ms",
                        "gpuUtilization": "92%",
                    },
                    "jobs": [
                        {
                            "clip": "corridor_take_01.mov",
                            "status": "Running",
                            "startedAt": "09:42",
                            "device": "CUDA: RTX 4090",
                        },
                        {
                            "clip": "hallway_pan_03.exr",
                            "status": "Queued",
                            "startedAt": "09:47",
                            "device": "Queue Slot 2",
                        },
                        {
                            "clip": "sceneB_closeup_08.mov",
                            "status": "Completed",
                            "startedAt": "09:10",
                            "device": "CUDA: RTX 4090",
                        },
                    ],
                }
            )
            return

        self._json({"error": "Not found"}, status=404)


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"Mock API listening on http://0.0.0.0:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
