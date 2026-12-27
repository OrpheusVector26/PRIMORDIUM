"""
PRIMORDIUM Streamable HTTP transport (MCP current standard).
Single endpoint, POST primary, optional SSE response streams.
"""
from __future__ import annotations
import json
import logging
from typing import Any, Callable, Optional
from aiohttp import web

logger = logging.getLogger("primordium.mcp.http")

class StreamableHTTPTransport:
    def __init__(self, message_handler: Callable):
        self.message_handler = message_handler

    async def handle_post(self, request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except Exception:
            return web.json_response({"error": "invalid_json"}, status=400)

        # Accept header check (simplified)
        accept = request.headers.get("Accept", "")
        want_sse = "text/event-stream" in accept

        result = await self.message_handler(body)

        if want_sse and isinstance(result, dict) and result.get("stream"):
            # Minimal SSE response
            async def sse_stream():
                yield f"data: {json.dumps(result)}\n\n"
            return web.Response(
                body=sse_stream(),
                content_type="text/event-stream",
                headers={"Cache-Control": "no-cache"},
            )
        return web.json_response(result)

    def make_app(self) -> web.Application:
        app = web.Application()
        app.router.add_post("/mcp", self.handle_post)
        app.router.add_get("/.well-known/agent-card.json", self._agent_card)
        return app

    async def _agent_card(self, request: web.Request) -> web.Response:
        from a2a.agent_card import default_card
        return web.json_response(default_card().to_well_known())
