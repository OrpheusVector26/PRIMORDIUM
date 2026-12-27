# PRIMORDIUM

**Governed Autonomous Agent Platform**  
Policy-first MCP + A2A + controlled web access.

## What This Is

PRIMORDIUM is a structured, production-oriented scaffold for a multi-protocol agent system:

- **MCP** (Model Context Protocol) – agent ↔ tools (stdio + Streamable HTTP)
- **A2A** (Agent2Agent) – agent ↔ agent (Agent Card + delegation stubs)
- **Policy Engine** – every call is authorized before execution
- **Evidence Ledger** – cryptographic chain-of-custody for outputs
- **Web Client** – policy-gated HTTP
- **Browser / CDP** – controlled, high-risk methods blocked by default

This is an advanced prototype / architecture foundation, not a finished forensic platform.

## Quick Start

```bash
cd PRIMORDIUM
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# Local stdio MCP (for Claude Desktop / Cursor)
python -m mcp.server

# HTTP mode (Streamable HTTP + Agent Card)
python -m mcp.server http
# → http://127.0.0.1:8080/mcp
# → http://127.0.0.1:8080/.well-known/agent-card.json
```

## Architecture

```
PRIMORDIUM/
├── mcp/                 # MCP server (stdio + Streamable HTTP)
├── a2a/                 # Agent Card + A2A stubs
├── core/                # PolicyEngine + Orchestrator
├── evidence/            # SHA3-512 Evidence Ledger
├── browser/             # CDP client (dangerous methods blocked)
├── web/                 # Policy-gated HTTP client
├── osint/               # Provider interfaces only (no live individual targeting)
├── intelligence/        # LLM router stubs
├── security/            # Future sandbox / tokens
├── tests/
└── data/                # Runtime ledger
```

## Safety Boundaries (Enforced)

- No unsandboxed shell execution
- No arbitrary JS evaluation (CDP Runtime.evaluate blocked)
- No live OSINT targeting of named individuals by default
- All tools pass through PolicyEngine
- Every successful call is ledgered

## Key Design Decisions

- MCP is the vertical tool bus
- A2A is the horizontal peer interface
- Streamable HTTP (current MCP standard) over deprecated pure SSE
- Policy before execution, evidence after

## Status

Prototype / Architecture Scaffold  
Realistic Production Readiness: ~65–68/100 after this integration

Highest-value next work:
1. Full A2A task lifecycle
2. Real Playwright accessibility adapter
3. Sandbox (gVisor / Podman)
4. Comprehensive tests + CI
5. Observability (OpenTelemetry)

## License

Apache-2.0

## Dec 23, 2026 integration (Ember, at Ben's direction)
- Evidence ledger replaced with stdlib-only hash-chained ledger: fsync on append, full chain verification, tamper refusal on load.
- PolicyEngine and Agent Card converted to stdlib dataclasses (no pydantic needed for core).
- Podman helper: optional `--runtime` (e.g. runsc/gVisor), read-only volume allowlist, kill-on-timeout.
- `sandbox_exec` wired through Orchestrator: requires SANDBOX_EXEC permission + human approval, result ledgered.
- Agent Card URLs point to github.com/OrpheusVector26/PRIMORDIUM.
- Tests: `python3 -m unittest discover -s tests -p 'test_integrated.py'` (8 tests, stdlib only).
