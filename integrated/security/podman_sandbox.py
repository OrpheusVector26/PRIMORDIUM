"""
PRIMORDIUM Podman Sandbox Helper
Rootless, capability-dropped isolation for tool execution.
"""
from __future__ import annotations
import asyncio
import shlex
from typing import List, Optional


def build_podman_command(
    image: str = "python:3.12-slim",
    workdir: str = "/work",
    memory: str = "2g",
    pids_limit: int = 512,
    network: str = "none",
    extra_volumes: Optional[List[str]] = None,
    command: Optional[List[str]] = None,
    runtime: Optional[str] = None,
    allowed_volume_roots: Optional[List[str]] = None,
) -> List[str]:
    """
    Build a hardened rootless Podman run command.
    Baseline flags based on current best practice for AI agent isolation.
    """
    cmd = ["podman", "run", "--rm"]
    if runtime:
        cmd.append(f"--runtime={runtime}")
    cmd += [
        "--user", "1000:1000",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--read-only",
        "--tmpfs", "/tmp",
        f"--memory={memory}",
        f"--pids-limit={pids_limit}",
        f"--network={network}",
        "-w", workdir,
    ]
    if extra_volumes:
        roots = [__import__('os').path.realpath(r) for r in (allowed_volume_roots or [])]
        for v in extra_volumes:
            host = __import__('os').path.realpath(v.split(':')[0])
            if not roots or not any(host == r or host.startswith(r + '/') for r in roots):
                raise ValueError(f"volume not in allowlist: {v}")
            if not v.endswith(':ro'):
                raise ValueError(f"volumes must be read-only (:ro): {v}")
            cmd.extend(["-v", v])
    cmd.append(image)
    if command:
        cmd.extend(command)
    return cmd


async def run_in_sandbox(
    command: List[str],
    image: str = "python:3.12-slim",
    timeout: float = 60.0,
    runtime: Optional[str] = None,
) -> dict:
    """Execute a command inside a hardened Podman container (async wrapper)."""
    full = build_podman_command(image=image, command=command, runtime=runtime)
    try:
        proc = await asyncio.create_subprocess_exec(
            *full,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return {
            "returncode": proc.returncode,
            "stdout": stdout.decode(errors="replace"),
            "stderr": stderr.decode(errors="replace"),
            "cmd": " ".join(shlex.quote(c) for c in full),
        }
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return {"error": "timeout", "killed": True, "cmd": " ".join(full)}
    except FileNotFoundError:
        return {"error": "podman_not_found", "note": "Install Podman for sandbox isolation"}
