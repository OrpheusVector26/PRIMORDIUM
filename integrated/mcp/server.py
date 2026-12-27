"""
PRIMORDIUM MCP Server – thin communication layer.
Supports stdio (default) and Streamable HTTP.
All tool calls are routed through PolicyEngine + EvidenceLedger.
"""
from __future__ import annotations
import asyncio
import json
import logging
from typing import Any, Dict, List

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, CallToolResult

from core.policy_engine import PolicyEngine, ToolRequest, RiskLevel
from evidence.ledger import EvidenceLedger

logger = logging.getLogger("primordium.mcp")
logging.basicConfig(level=logging.INFO)

server = Server("primordium")
policy = PolicyEngine()
ledger = EvidenceLedger("data/evidence_ledger.jsonl")


@server.list_tools()
async def list_tools() -> List[Tool]:
    return [
        Tool(
            name="browser_navigate",
            description="Navigate to a URL (policy-gated).",
            inputSchema={"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
        ),
        Tool(
            name="browser_snapshot",
            description="Capture accessibility tree snapshot (preferred over screenshots).",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="domain_intel",
            description="Domain WHOIS + basic records (no individual targeting).",
            inputSchema={"type": "object", "properties": {"domain": {"type": "string"}}, "required": ["domain"]},
        ),
        Tool(
            name="web_fetch",
            description="Policy-gated HTTP fetch (preview only).",
            inputSchema={"type": "object", "properties": {"url": {"type": "string"}, "method": {"type": "string", "default": "GET"}}, "required": ["url"]},
        ),
        Tool(
            name="llm_generate",
            description="Route prompt through LLM router with verification (stub).",
            inputSchema={"type": "object", "properties": {"prompt": {"type": "string"}, "model": {"type": "string", "default": "default"}}, "required": ["prompt"]},
        ),
        Tool(
            name="policy_status",
            description="Inspect current policy decisions and enabled permissions.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="a2a_delegate",
            description="Delegate a task to a remote A2A agent (stub).",
            inputSchema={"type": "object", "properties": {"agent_url": {"type": "string"}, "message": {"type": "string"}}, "required": ["agent_url", "message"]},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any] | None) -> CallToolResult:
    args = arguments or {}
    request = ToolRequest(tool_name=name, arguments=args)

    decision = policy.evaluate(request)
    if not decision.allowed:
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps({
                "error": "policy_denied",
                "reason": decision.reason,
                "risk": decision.risk.value,
                "audit_id": decision.audit_id,
            }))],
            isError=True,
        )

    result: Any
    if name == "browser_navigate":
        result = {"status": "stub", "url": args.get("url"), "note": "Playwright/CDP adapter not live"}
    elif name == "browser_snapshot":
        result = {"status": "stub", "note": "Accessibility snapshot via Playwright preferred"}
    elif name == "domain_intel":
        result = {"status": "stub", "domain": args.get("domain"), "note": "Provider interface only"}
    elif name == "web_fetch":
        from web.client import WebClient
        wc = WebClient(policy=policy)
        result = await wc.fetch(args.get("url", ""), method=args.get("method", "GET"))
        await wc.close()
    elif name == "llm_generate":
        result = {"status": "stub", "prompt_len": len(args.get("prompt", "")), "note": "LLM router stub"}
    elif name == "policy_status":
        result = {
            "enabled": [p.value for p in policy.enabled],
            "denied": [p.value for p in policy.denied],
        }
    elif name == "a2a_delegate":
        result = {"status": "stub", "agent_url": args.get("agent_url"), "note": "A2A client not fully wired"}
    else:
        result = {"error": f"Unknown tool: {name}"}

    record = ledger.append(
        tool_name=name,
        arguments=args,
        result=result,
        claim_summary=f"Executed {name}",
        confidence=0.6 if decision.risk == RiskLevel.LOW else 0.4,
    )

    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps({
            "result": result,
            "audit_id": decision.audit_id,
            "evidence_id": record.id,
            "risk": decision.risk.value,
        }, default=str))]
    )


async def main_stdio():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


async def main_http(host: str = "127.0.0.1", port: int = 8080):
    from mcp.streamable_http import StreamableHTTPTransport
    # Minimal bridge: for full production use a proper MCP HTTP SDK adapter
    async def handler(body):
        # Very simplified – real implementation would map JSON-RPC fully
        return {"jsonrpc": "2.0", "result": {"status": "primordium_http_alive"}, "id": body.get("id")}
    transport = StreamableHTTPTransport(handler)
    app = transport.make_app()
    from aiohttp import web
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info("PRIMORDIUM Streamable HTTP listening on http://%s:%s/mcp", host, port)
    logger.info("Agent Card at http://%s:%s/.well-known/agent-card.json", host, port)
    await asyncio.Event().wait()


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "http":
        asyncio.run(main_http())
    else:
        asyncio.run(main_stdio())
