"""
Tools for Prometheus MCP
"""
import os
from typing import Dict, Any

import httpx

PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://prometheus:9090")

async def query_instant(query: str) -> Dict[str, Any]:
    """
    Execute an instant query against Prometheus.
    """
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": query}
        )
        response.raise_for_status()
        return response.json()

async def query_range(query: str, start: str, end: str, step: str) -> Dict[str, Any]:
    """
    Execute a range query against Prometheus.
    start/end should be RFC3339 or unix timestamp.
    step is duration (e.g. '15s').
    """
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{PROMETHEUS_URL}/api/v1/query_range",
            params={
                "query": query,
                "start": start,
                "end": end,
                "step": step
            }
        )
        response.raise_for_status()
        return response.json()

async def active_alerts() -> Dict[str, Any]:
    """
    Get all active alerts from Prometheus.
    """
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{PROMETHEUS_URL}/api/v1/alerts")
        response.raise_for_status()
        return response.json()
