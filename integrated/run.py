#!/usr/bin/env python3
"""PRIMORDIUM entry point."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    from mcp.server import main_stdio, main_http
    import asyncio
    if len(sys.argv) > 1 and sys.argv[1] == "http":
        asyncio.run(main_http())
    else:
        asyncio.run(main_stdio())
