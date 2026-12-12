"""Preview the page as andrewandjelic.com would serve it: /oleo/ from this project's web folder, everything
else (the home page, its styles and pictures) from the site's own folder. Nothing is cached.

    python oleo_suspension/tools/serve_web.py [port] [folder for check pictures]          then open http://localhost:8795/oleo/
"""
import functools
import http.server
import os
import pathlib
import sys

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"
SITE = pathlib.Path(os.environ.get("SITE_DIR", "F:/Coding Projects/andrewandjelic-site/site"))


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean == "/oleo":
            clean = "/oleo/"
        if clean.startswith("/oleo/"):
            rel = clean[len("/oleo/"):]
            if not rel or rel.endswith("/"):
                rel += "index.html"
            return str(WEB / rel)
        return str(SITE / clean.lstrip("/"))

    def do_POST(self):
        """Checking aid, off unless a folder is given as the third argument: a page may save a picture of
        itself (POST /__shot/name.png) into that folder, so a view can be looked at full size."""
        name = pathlib.PurePosixPath(self.path.split("?", 1)[0]).name
        if SHOTS is None or not self.path.startswith("/__shot/") or not name.endswith(".png") or self.client_address[0] != "127.0.0.1":
            self.send_error(404)
            return
        data = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20_000_000))
        (SHOTS / name).write_bytes(data)
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


SHOTS = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8795
    http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(SITE))).serve_forever()
