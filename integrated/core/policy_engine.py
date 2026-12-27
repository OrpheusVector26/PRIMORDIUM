"""
PRIMORDIUM Policy Engine
Every tool invocation must pass through here.
"""
from __future__ import annotations
from enum import Enum
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Permission(str, Enum):
    BROWSER_NAVIGATE = "browser.navigate"
    BROWSER_SNAPSHOT = "browser.snapshot"
    BROWSER_EVALUATE = "browser.evaluate"  # gated / disabled by default
    FS_READ = "fs.read"
    FS_WRITE = "fs.write"
    SHELL_EXEC = "shell.exec"  # disabled by default
    OSINT_LOOKUP = "osint.lookup"
    LLM_GENERATE = "llm.generate"
    NETWORK = "network"
    WEB_FETCH = "web.fetch"
    A2A_DELEGATE = "a2a.delegate"
    A2A_ACCEPT = "a2a.accept"
    SANDBOX_EXEC = "sandbox.exec"  # podman-isolated, human-approved


@dataclass
class PolicyDecision:
    allowed: bool
    risk: RiskLevel
    reason: str
    required_permissions: List[Permission] = field(default_factory=list)
    requires_human: bool = False
    audit_id: str = ""


@dataclass
class ToolRequest:
    tool_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    caller: str = "unknown"
    session_id: Optional[str] = None


DEFAULT_TOOL_PERMISSIONS: Dict[str, List[Permission]] = {
    "browser_navigate": [Permission.BROWSER_NAVIGATE],
    "browser_snapshot": [Permission.BROWSER_SNAPSHOT],
    "browser_click": [Permission.BROWSER_NAVIGATE],
    "phone_lookup": [Permission.OSINT_LOOKUP, Permission.NETWORK],
    "email_breach": [Permission.OSINT_LOOKUP, Permission.NETWORK],
    "domain_intel": [Permission.OSINT_LOOKUP, Permission.NETWORK],
    "llm_generate": [Permission.LLM_GENERATE],
    "web_fetch": [Permission.WEB_FETCH, Permission.NETWORK],
    "a2a_delegate": [Permission.A2A_DELEGATE],
    "a2a_accept": [Permission.A2A_ACCEPT],
    "cherry_run_command": [Permission.SHELL_EXEC],
    "cherry_atomic_write": [Permission.FS_WRITE],
    "policy_status": [],
    "sandbox_exec": [Permission.SANDBOX_EXEC],
}


class PolicyEngine:
    def __init__(self, enabled_permissions: Optional[List[Permission]] = None):
        self.enabled = set(enabled_permissions or [
            Permission.BROWSER_NAVIGATE,
            Permission.BROWSER_SNAPSHOT,
            Permission.FS_READ,
            Permission.LLM_GENERATE,
            Permission.OSINT_LOOKUP,
            Permission.NETWORK,
            Permission.WEB_FETCH,
            Permission.A2A_DELEGATE,
            Permission.A2A_ACCEPT,
        ])
        self.denied = {
            Permission.BROWSER_EVALUATE,
            Permission.SHELL_EXEC,
        }

    def evaluate(self, request: ToolRequest) -> PolicyDecision:
        required = DEFAULT_TOOL_PERMISSIONS.get(request.tool_name, [])
        audit_id = hashlib.sha256(
            f"{request.tool_name}:{json.dumps(request.arguments, sort_keys=True)}:{datetime.now(timezone.utc).isoformat()}".encode()
        ).hexdigest()[:16]

        for perm in required:
            if perm in self.denied:
                return PolicyDecision(
                    allowed=False,
                    risk=RiskLevel.CRITICAL,
                    reason=f"Permission {perm.value} is globally denied",
                    required_permissions=required,
                    requires_human=True,
                    audit_id=audit_id,
                )

        missing = [p for p in required if p not in self.enabled]
        if missing:
            return PolicyDecision(
                allowed=False,
                risk=RiskLevel.HIGH,
                reason=f"Missing permissions: {[p.value for p in missing]}",
                required_permissions=required,
                requires_human=True,
                audit_id=audit_id,
            )

        if Permission.SANDBOX_EXEC in required:
            return PolicyDecision(allowed=True, risk=RiskLevel.HIGH,
                reason='Sandbox execution allowed only with human approval',
                required_permissions=required, requires_human=True, audit_id=audit_id)
        risk = RiskLevel.LOW
        if Permission.FS_WRITE in required or Permission.OSINT_LOOKUP in required or Permission.WEB_FETCH in required:
            risk = RiskLevel.MEDIUM
        if Permission.SHELL_EXEC in required or Permission.BROWSER_EVALUATE in required:
            risk = RiskLevel.CRITICAL

        return PolicyDecision(
            allowed=True,
            risk=risk,
            reason="Policy check passed",
            required_permissions=required,
            requires_human=False,
            audit_id=audit_id,
        )
