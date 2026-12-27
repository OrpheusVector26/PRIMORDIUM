"""
PRIMORDIUM Web Client – policy-gated HTTP access.
"""
from __future__ import annotations
import httpx
from typing import Any, Dict, Optional
from core.policy_engine import PolicyEngine, ToolRequest, Permission

class WebClient:
    def __init__(self, policy: Optional[PolicyEngine] = None, timeout: float = 30.0):
        self.policy = policy or PolicyEngine()
        self.client = httpx.AsyncClient(timeout=timeout, follow_redirects=True)
        self.allowed_schemes = {"http", "https"}

    async def fetch(self, url: str, method: str = "GET", **kwargs) -> Dict[str, Any]:
        req = ToolRequest(tool_name="web_fetch", arguments={"url": url, "method": method})
        decision = self.policy.evaluate(req)
        if not decision.allowed:
            return {"error": "policy_denied", "reason": decision.reason, "audit_id": decision.audit_id}

        if not url.startswith(("http://", "https://")):
            return {"error": "invalid_scheme", "reason": "Only http/https allowed"}

        try:
            resp = await self.client.request(method, url, **kwargs)
            return {
                "status_code": resp.status_code,
                "headers": dict(resp.headers),
                "url": str(resp.url),
                "content_preview": resp.text[:2000] if resp.text else None,
                "audit_id": decision.audit_id,
            }
        except Exception as e:
            return {"error": str(e), "audit_id": decision.audit_id}

    async def close(self):
        await self.client.aclose()
