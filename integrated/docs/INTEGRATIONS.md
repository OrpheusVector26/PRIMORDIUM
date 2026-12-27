# PRIMORDIUM Integration Notes

## Official A2A

- **a2aproject/a2a-python** – Official Python SDK (recommended)
  ```bash
  pip install a2a-sdk
  ```
- **a2aproject/a2a-samples** – Reference agents and hosts
- Agent Card served at `/.well-known/agent-card.json` (A2A v1.0 compliant)

## MCP ↔ A2A Bridge Patterns

- Use PRIMORDIUM MCP tools from an A2A agent, or
- Expose A2A agents as MCP tools via projects such as a2anet/a2a-mcp

## Podman Isolation

See `security/podman_sandbox.py`.

Baseline:
```bash
podman run --rm --user 1000:1000 --cap-drop=ALL \
  --security-opt=no-new-privileges --read-only --tmpfs /tmp \
  --memory=2g --pids-limit=512 --network=none ...
```

Escalate with `--runtime=runsc` (gVisor) when available.
