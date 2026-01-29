"""
Loki MCP Tools
"""

import httpx
from typing import Dict, Any, Optional
import os
import time

LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100")


async def search_logs(
    query: str, start: str, end: str, limit: int = 50
) -> Dict[str, Any]:
    """
    Search Loki logs using LogQL.
    """
    params = {"query": query, "start": start, "end": end, "limit": limit}

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{LOKI_URL}/loki/api/v1/query_range", params=params
        )
        response.raise_for_status()
        return response.json()


def parse_window_to_seconds(window: str) -> int:
    """
    Helper to parse window to seconds; Loki query_range uses start/end in *nanoseconds*.
    """
    try:
        if window.endswith("h"):
            return int(window[:-1]) * 3600
        elif window.endswith("m"):
            return int(window[:-1]) * 60
        elif window.endswith("s"):
            return int(window[:-1])
        return int(window)
    except Exception:
        return 3600  # Default to 1h


async def error_samples(
    service: str, window: str = "1h", limit: int = 20
) -> Dict[str, Any]:
    """
    Helper to quickly get recent error logs for a service.
    Uses structured labels: {service="{service}", status=~"5.."}}
    """
    # Calculate time window
    seconds = parse_window_to_seconds(window)
    now_ns = int(time.time() * 1e9)
    start_ns = now_ns - (seconds * 1000000000)

    # Use structured query as recommended
    query = f'{{service="{service}", status=~"5.."}}'

    params = {
        "query": query,
        "limit": limit,
        "start": str(start_ns),
        "end": str(now_ns),
    }

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{LOKI_URL}/loki/api/v1/query_range", params=params
        )
        try:
            response.raise_for_status()
        except Exception as e:
            return {"error": str(e), "body": response.text}

        return response.json()
