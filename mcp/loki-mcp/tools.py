import httpx
from typing import Dict, Any, List, Optional
import os
import time

LOKI_URL = os.getenv("LOKI_URL", "http://loki:3100")

async def search_logs(query: str, limit: int = 50, start: Optional[str] = None, end: Optional[str] = None) -> Dict[str, Any]:
    """
    Search Loki logs using LogQL.
    """
    params = {
        "query": query,
        "limit": limit
    }
    if start: params["start"] = start
    if end: params["end"] = end
    
    # Defaults to last 1 hour if not specified? 
    # Actually Loki defaults are often specific. 
    # It's better to provide a default time range if none is given, otherwise it might look at a tiny window.
    # However, for tool simplicity, we let Loki defaults apply or client specify.
    
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{LOKI_URL}/loki/api/v1/query_range",
            params=params
        )
        response.raise_for_status()
        return response.json()

async def error_samples(service: str, window: str = "1h", limit: int = 20) -> Dict[str, Any]:
    """
    Helper to quickly get recent error logs for a service.
    Query: {service="{service}"} |~ "error|exception|fail" [window]
    Wait, LogQL syntax for filter is: {selector} |= "text"
    """
    # Using regex filter for errors
    query = f'{{service="{service}"}} |~ "(?i)error|exception|fail|critical"'
    
    # Using 'query_range' effectively with a step/limit or just 'query_range' for recent logs
    # To get raw logs over a range:
    params = {
        "query": query,
        "limit": limit,
        # We need a start time for "last 1h"
        "start": str(int((time.time() - 3600 if window == "1h" else time.time() - 3600) * 1e9)) # nanoseconds for Loki?
        # Loki API accepts unix epoch seconds or nanoseconds. requests uses seconds usually or string.
    }
    # Easier: use 'since' param? Loki API doesn't support 'since'. It needs 'start' and 'end'.
    # Actually, simplest is to just run the query and let Loki default to 'now' for end.
    
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{LOKI_URL}/loki/api/v1/query_range", params=params)
        try:
             response.raise_for_status()
        except Exception as e:
             return {"error": str(e), "body": response.text}
             
        return response.json()
