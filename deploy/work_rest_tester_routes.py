"""Read-only delivery of the fictional browser tester through the public Demo gate."""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route


PUBLIC_PATH = "/__demo/work-rest-test/"
ASSET_ROOT = Path(__file__).with_name("work_rest_tester")
ASSETS = {
    "index.html": "text/html",
    "host.css": "text/css",
    "work_rest.css": "text/css",
    "pilot.css": "text/css",
    "policy.js": "application/javascript",
    "data.js": "application/javascript",
    "tester_store.js": "application/javascript",
    "pilot_pdf.js": "application/javascript",
    "pilot.js": "application/javascript",
    "host.js": "application/javascript",
    "sample_data.js": "application/javascript",
    "sample.js": "application/javascript",
    "sample.css": "text/css",
}
EXPIRY_MARKER = b'<meta name="wavelink-visit-expires" content="0">'
PAGE_HEADERS = {
    "Cache-Control": "private, no-store",
    "X-Robots-Tag": "noindex, nofollow",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "style-src-elem 'self'; style-src-attr 'unsafe-inline'; img-src data:; connect-src 'none'; "
        "object-src 'none'; worker-src 'none'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'none'"
    ),
}
ENTRY_REQUIRED = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    '<title>WaveLink Demo</title></head><body><main><h1>WaveLink Demo</h1>'
    '<p>Start a Demo visit to try Work &amp; Rest.</p>'
    '<p lang="pt-BR">Inicie uma visita ao Demo para testar Trabalho e descanso.</p>'
    '<a href="/__demo/public?area=hr&amp;tester=work-rest">Open Demo / Abrir Demo</a>'
    '</main></body></html>'
).encode("utf-8")


def enabled(gate):
    # Only the Demo entrypoint starts this gate; its child process omits deployment mode.
    return (os.environ.get("WAVELINK_WORK_REST_TESTER") == "1"
            and os.environ.get("WAVELINK_DEPLOYMENT_MODE", "DEMO") == "DEMO"
            and gate.public_entry and gate.showcase is not None)


def respond(status, content=b"", *, mime=None, head=False, extra=None):
    headers = {**PAGE_HEADERS, "Content-Length": str(len(content)), **(extra or {})}
    return Response(b"" if head else content, status_code=status, media_type=mime, headers=headers)


class PublicTester:
    def __init__(self, gate, cookie_name):
        self.gate = gate
        self.cookie_name = cookie_name

    async def __call__(self, scope, receive, send):
        request = Request(scope, receive)
        response = await self.serve(request)
        await response(scope, receive, send)

    async def serve(self, request):
        if not enabled(self.gate):
            return respond(404)
        if request.method not in ("GET", "HEAD"):
            return respond(405, extra={"Allow": "GET, HEAD"})
        head = request.method == "HEAD"
        name = request.path_params.get("asset", "") or "index.html"
        if name not in ASSETS:
            return respond(404)
        token = request.cookies.get(self.cookie_name)
        if not self.gate.valid(token, "public-session"):
            return respond(401, ENTRY_REQUIRED if name == "index.html" else b"",
                           mime="text/html" if name == "index.html" else None, head=head)
        if request.url.path == PUBLIC_PATH.rstrip("/"):
            return respond(307, extra={"Location": PUBLIC_PATH})
        try:
            content = await run_in_threadpool((ASSET_ROOT / name).read_bytes)
        except OSError:
            return respond(503)
        if name == "index.html":
            if content.count(EXPIRY_MARKER) != 1:
                return respond(503)
            # Gate.valid already authenticated the signature, audience, kind and expiry.
            # Render only the integer deadline. The credential never enters browser JavaScript.
            body = token.partition(".")[0].encode("ascii")
            expires = json.loads(base64.urlsafe_b64decode(body + b"=" * (-len(body) % 4)))["exp"]
            deadline = b'<meta name="wavelink-visit-expires" content="' + str(expires).encode("ascii") + b'">'
            content = content.replace(EXPIRY_MARKER, deadline)
        return respond(200, content, mime=ASSETS[name], head=head)


def public_tester_routes(gate, public_cookie):
    if not enabled(gate):
        return []
    endpoint = PublicTester(gate, public_cookie)
    # The endpoint handles all methods so errors receive the same privacy/cache policy.
    return [Route(PUBLIC_PATH.rstrip("/"), endpoint),
            Route(PUBLIC_PATH + "{asset:path}", endpoint)]
