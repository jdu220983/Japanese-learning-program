"""Reject oversized request bodies before the application reads or parses them."""
from __future__ import annotations

import json
import re

from app.core.config import MAX_REQUEST_BYTES

UPLOAD_LIMIT = 2 * 1024 * 1024 + 1024  # images: the endpoints enforce exactly 2 MB themselves
UPLOAD_PATHS = re.compile(r"^/api/v1/(me/avatar|admin/(vocabulary/items|kanji)/[^/]+/image)$")


class BodySizeLimitMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        limit = UPLOAD_LIMIT if UPLOAD_PATHS.match(scope["path"]) else MAX_REQUEST_BYTES
        headers = dict(scope.get("headers") or [])
        declared = headers.get(b"content-length")
        if declared is not None and declared.isdigit() and int(declared) > limit:
            await self._reject(send)
            return

        # Read the body here (at most `limit` bytes), then hand it to the app.
        # This also covers chunked uploads that have no Content-Length.
        chunks, received = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            received += len(chunk)
            if received > limit:
                await self._reject(send)
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        replayed = False

        async def replay_receive():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        await self.app(scope, replay_receive, send)

    @staticmethod
    async def _reject(send):
        body = json.dumps({"detail": {"code": "payload_too_large", "message": "Request body is too large"}}).encode()
        await send({"type": "http.response.start", "status": 413,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
