"""
PRIMORDIUM Orchestrator – coordinates policy, tools, and evidence.
"""

from __future__ import annotations
from typing import Any, Dict
from core.policy_engine import PolicyEngine, ToolRequest
from evidence.ledger import EvidenceLedger


class Orchestrator:
    def __init__(self):
        self.policy = PolicyEngine()
        self.ledger = EvidenceLedger()

    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        request = ToolRequest(tool_name=tool_name, arguments=arguments)
        decision = self.policy.evaluate(request)
        if not decision.allowed:
            return {
                "allowed": False,
                "reason": decision.reason,
                "risk": decision.risk.value,
                "audit_id": decision.audit_id,
            }
        if tool_name == "sandbox_exec":
            if decision.requires_human and not arguments.get("human_approved"):
                return {"allowed": False, "reason": "sandbox_exec requires human approval",
                        "risk": decision.risk.value, "audit_id": decision.audit_id}
            from security.podman_sandbox import run_in_sandbox
            result = await run_in_sandbox(
                list(arguments.get("command") or []),
                image=arguments.get("image", "python:3.12-slim"),
                timeout=float(arguments.get("timeout", 60.0)),
                runtime=arguments.get("runtime"))
            record = self.ledger.append(tool_name, arguments, result,
                                        f"Sandbox exec: {arguments.get('command')}", confidence=0.8)
            return {"allowed": True, "tool": tool_name, "result": result,
                    "audit_id": decision.audit_id, "evidence_id": record.id}
        # Real dispatch would go here
        return {
            "allowed": True,
            "tool": tool_name,
            "audit_id": decision.audit_id,
            "note": "Orchestrator ready – attach concrete adapters",
        }
