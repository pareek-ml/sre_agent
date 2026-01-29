from fastapi import FastAPI, Request, Response
from mcp.server.sse import SseServerTransport
from mcp.server import Server
import mcp.types as types
import uvicorn
from tools import notify_slack, create_github_issue

app = FastAPI()

# Create MCP Server
server = Server("actions-mcp")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="notify_slack",
            description="Send a message to a Slack channel",
            inputSchema={
                "type": "object",
                "properties": {
                    "channel": {
                        "type": "string",
                        "description": "Channel hash or name",
                    },
                    "message": {"type": "string", "description": "Message content"},
                },
                "required": ["channel", "message"],
            },
        ),
        types.Tool(
            name="create_github_issue",
            description="Create a GitHub issue in 'owner/repo'.",
            inputSchema={
                "type": "object",
                "properties": {
                    "repo": {
                        "type": "string",
                        "description": "Repository in format owner/repo",
                    },
                    "title": {"type": "string", "description": "Issue title"},
                    "body": {"type": "string", "description": "Issue body (markdown)"},
                    "labels": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of labels",
                    },
                },
                "required": ["repo", "title", "body"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(
    name: str, arguments: dict
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    try:
        if name == "notify_slack":
            result = await notify_slack(arguments["channel"], arguments["message"])
            return [types.TextContent(type="text", text=result)]

        elif name == "create_github_issue":
            result = await create_github_issue(
                arguments["repo"],
                arguments["title"],
                arguments["body"],
                arguments.get("labels", []),
            )
            return [types.TextContent(type="text", text=result)]

        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]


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
