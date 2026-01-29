"""
Main entry point for the Loki MCP server.
"""

from fastapi import FastAPI, Request, Response
from mcp.server.sse import SseServerTransport
from mcp.server import Server
import mcp.types as types
import uvicorn
import json
from tools import search_logs, error_samples

app = FastAPI()

# Create MCP Server
server = Server("loki-mcp")

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_logs",
            description="Search logs using LogQL",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "LogQL query (e.g. '{service=\"telemetry-gen\"}')"},
                    "start": {"type": "string", "description": "Start time (Unix timestamp in nanoseconds (string))"},
                    "end": {"type": "string", "description": "End time (Unix timestamp in nanoseconds (string))"},
                    "limit": {"type": "integer", "description": "Max logs to return (default 50)"}
                },
                "required": ["query", "start", "end"]
            }
        ),
        types.Tool(
            name="error_samples",
            description="Quickly fetch error logs for a service",
            inputSchema={
                "type": "object",
                "properties": {
                    "service": {"type": "string", "description": "Service name"},
                    "limit": {"type": "integer", "description": "Max logs (default 20)"},
                    "window": {"type": "string", "description": "Time window (e.g. '1h', '30m')"}
                },
                "required": ["service"]
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    try:
        if name == "search_logs":
            limit = arguments.get("limit", 50)
            start = arguments.get("start")
            end = arguments.get("end")
            data = await search_logs(arguments["query"], start=start, end=end, limit=limit)
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

        elif name == "error_samples":
            limit = arguments.get("limit", 20)
            window = arguments.get("window", "1h")
            data = await error_samples(arguments["service"], limit=limit, window=window)
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]

sse = SseServerTransport("/messages")

@app.get("/sse")
async def handle_sse(request: Request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())



class NoOpResponse(Response):
    async def __call__(self, scope, receive, send):
        return

@app.post("/messages")
async def handle_messages(request: Request):
    await sse.handle_post_message(request.scope, request.receive, request._send)
    return NoOpResponse()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
