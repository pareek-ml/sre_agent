"""
Main entry point for the Prometheus MCP server.
"""

from fastapi import FastAPI, Request, Response
from mcp.server.sse import SseServerTransport
from mcp.server import Server
import mcp.types as types
import uvicorn
import json
from tools import active_alerts, query_instant, query_range

app = FastAPI()

# Create MCP Server
server = Server("prom-mcp")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="query_instant",
            description="Execute an instant query against Prometheus",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "PromQL query"}
                },
                "required": ["query"],
            },
        ),
        types.Tool(
            name="query_range",
            description="Execute a range query against Prometheus",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "PromQL query"},
                    "start": {
                        "type": "string",
                        "description": "Start timestamp (RFC3339)",
                    },
                    "end": {"type": "string", "description": "End timestamp (RFC3339)"},
                    "step": {
                        "type": "string",
                        "description": "Step duration (e.g. 15s)",
                    },
                },
                "required": ["query", "start", "end", "step"],
            },
        ),
        types.Tool(
            name="active_alerts",
            description="Get active alerts from Prometheus",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@server.call_tool()
async def call_tool(
    name: str, arguments: dict
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    try:
        if name == "query_instant":
            data = await query_instant(arguments["query"])
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

        elif name == "query_range":
            data = await query_range(
                arguments["query"],
                arguments["start"],
                arguments["end"],
                arguments["step"],
            )
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

        elif name == "active_alerts":
            data = await active_alerts()
            return [types.TextContent(type="text", text=json.dumps(data, indent=2))]
        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]


# SSE Transport Setup using FastAPI
sse = SseServerTransport("/messages")


@app.get("/sse")
async def handle_sse(request: Request):
    async with sse.connect_sse(request.scope, request.receive, request._send) as (
        read_stream,
        write_stream,
    ):
        await server.run(
            read_stream, write_stream, server.create_initialization_options()
        )


class NoOpResponse(Response):
    async def __call__(self, scope, receive, send):
        return


@app.post("/messages")
async def handle_messages(request: Request):
    await sse.handle_post_message(request.scope, request.receive, request._send)
    return NoOpResponse()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
