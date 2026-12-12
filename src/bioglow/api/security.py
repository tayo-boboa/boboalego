"""Security headers for LAN and tunnel exposure (T-031, SAF-09).

The app is local-first, but LAN and tunnel modes put it on a network. These
headers keep it out of indexes and frames, stop MIME sniffing, limit powerful
browser features, and force HTTPS transport security when a proxy terminates
TLS (ngrok forwards ``X-Forwarded-Proto``).
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from starlette.middleware.base import (
    BaseHTTPMiddleware,
    RequestResponseEndpoint,
)
from starlette.responses import Response

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "media-src 'self' blob:; "
    "connect-src 'self'"
)

PERMISSIONS_POLICY = (
    "camera=(), geolocation=(), payment=(), usb=(), "
    "microphone=(self)"
)


def _scheme(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-proto", "")
    first = forwarded.split(",")[0].strip().lower()
    return first or request.url.scheme


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("X-Frame-Options", "DENY")
        headers.setdefault("Referrer-Policy", "no-referrer")
        headers.setdefault("X-Robots-Tag", "noindex, nofollow")
        headers.setdefault("Permissions-Policy", PERMISSIONS_POLICY)
        headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        if _scheme(request) == "https":
            headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        path = request.url.path
        if (
            path.startswith("/api/")
            or path in {"/", "/index.html"}
            or path.endswith("/index.html")
        ):
            headers.setdefault("Cache-Control", "no-store")
        return response


def install_security_headers(app: FastAPI) -> None:
    app.add_middleware(SecurityHeadersMiddleware)
