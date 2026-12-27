"""
PRIMORDIUM CDP WebSocket Client
Controlled, policy-gated low-level browser control.
Arbitrary Runtime.evaluate is NOT exposed by default.
"""

from __future__ import annotations
import asyncio
import json
import uuid
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class CDPClient:
    """Minimal CDP client with async message queue and future-based correlation."""

    def __init__(self, ws_endpoint: str = "ws://127.0.0.1:9222/devtools/browser"):
        self.ws_endpoint = ws_endpoint
        self.ws = None
        self.message_queue: asyncio.Queue = asyncio.Queue()
        self.pending: Dict[str, asyncio.Future] = {}
        self.listener_task: Optional[asyncio.Task] = None
        self._closed = False

    async def connect(self):
        try:
            import websockets
        except ImportError:
            raise RuntimeError("websockets package required: pip install websockets")

        self.ws = await websockets.connect(self.ws_endpoint)
        self.listener_task = asyncio.create_task(self._message_listener())
        logger.info("CDP connected to %s", self.ws_endpoint)
        return self

    async def _message_listener(self):
        try:
            async for message in self.ws:
                if self._closed:
                    break
                data = json.loads(message)
                msg_id = data.get("id")
                if msg_id and msg_id in self.pending:
                    future = self.pending.pop(msg_id)
                    if "error" in data:
                        future.set_exception(RuntimeError(str(data["error"])))
                    else:
                        future.set_result(data.get("result", data))
                else:
                    # Event / notification
                    await self.message_queue.put(data)
        except Exception as e:
            logger.exception("CDP listener error: %s", e)

    async def send_command(
        self, method: str, params: Optional[Dict[str, Any]] = None, timeout: float = 30.0
    ) -> Dict[str, Any]:
        if not self.ws:
            await self.connect()

        # Safety: block dangerous methods by default
        blocked = {"Runtime.evaluate", "Runtime.callFunctionOn", "Debugger.setBreakpoint"}
        if method in blocked:
            raise PermissionError(f"CDP method {method} is blocked by PRIMORDIUM policy")

        msg_id = str(uuid.uuid4())
        command = {"id": msg_id, "method": method, "params": params or {}}
        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self.pending[msg_id] = future

        await self.ws.send(json.dumps(command))
        try:
            return await asyncio.wait_for(future, timeout)
        except asyncio.TimeoutError:
            self.pending.pop(msg_id, None)
            raise TimeoutError(f"CDP command {method} timed out")

    async def close(self):
        self._closed = True
        if self.listener_task:
            self.listener_task.cancel()
            try:
                await self.listener_task
            except asyncio.CancelledError:
                pass
        if self.ws:
            await self.ws.close()
