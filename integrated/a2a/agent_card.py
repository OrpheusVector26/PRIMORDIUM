"""
PRIMORDIUM A2A Agent Card – A2A Protocol v1.0 compliant.
Served at /.well-known/agent-card.json
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class Skill:
    id: str
    name: str
    description: str
    tags: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)


@dataclass
class AgentInterface:
    url: str
    protocolBinding: str = "JSONRPC"  # or HTTP+JSON, GRPC
    protocolVersion: str = "1.0"
    tenant: Optional[str] = None


@dataclass
class AgentCapabilities:
    streaming: bool = True
    pushNotifications: bool = False
    extendedAgentCard: bool = False
    extensions: List[Any] = field(default_factory=list)


@dataclass
class AgentCard:
    name: str = "PRIMORDIUM"
    description: str = (
        "Governed autonomous agent platform. Policy-first MCP tool bus + A2A peer interface. "
        "All tool calls pass through a PolicyEngine; outputs are cryptographically ledgered."
    )
    version: str = "0.2.0"
    supportedInterfaces: List[AgentInterface] = field(default_factory=list)
    capabilities: AgentCapabilities = field(default_factory=AgentCapabilities)
    defaultInputModes: List[str] = field(default_factory=lambda: ["text/plain", "application/json"])
    defaultOutputModes: List[str] = field(default_factory=lambda: ["text/plain", "application/json"])
    skills: List[Skill] = field(default_factory=list)
    provider: Optional[Dict[str, str]] = None
    documentationUrl: Optional[str] = None

    def to_well_known(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


def default_card(base_url: str = "http://127.0.0.1:8080") -> AgentCard:
    return AgentCard(
        supportedInterfaces=[
            AgentInterface(
                url=f"{base_url}/mcp",
                protocolBinding="JSONRPC",
                protocolVersion="1.0",
            )
        ],
        skills=[
            Skill(
                id="policy_status",
                name="Policy Status",
                description="Inspect current policy decisions and enabled permissions.",
                tags=["governance", "policy"],
            ),
            Skill(
                id="web_fetch",
                name="Web Fetch",
                description="Policy-gated HTTP request (preview only).",
                tags=["web", "network"],
            ),
            Skill(
                id="browser_snapshot",
                name="Browser Snapshot",
                description="Accessibility tree snapshot (stub / Playwright preferred).",
                tags=["browser"],
            ),
            Skill(
                id="domain_intel",
                name="Domain Intel",
                description="Basic domain information (provider interface only).",
                tags=["osint"],
            ),
            Skill(
                id="a2a_delegate",
                name="A2A Delegate",
                description="Delegate a task to a remote A2A agent (stub).",
                tags=["a2a", "delegation"],
            ),
        ],
        provider={"organization": "PRIMORDIUM", "url": "https://github.com/OrpheusVector26/PRIMORDIUM"},
        documentationUrl="https://github.com/OrpheusVector26/PRIMORDIUM",
    )
