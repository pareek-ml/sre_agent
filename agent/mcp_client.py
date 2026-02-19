import asyncio
from mcp.client.sse import sse_client
from mcp.client.session import ClientSession
from contextlib import asynccontextmanager


class MCPClient:
    def __init__(self, url: str):
        self.url = url
        self.session: ClientSession | None = None
        self.read_stream = None
        self.write_stream = None
        self._exit_stack = None

    async def connect(self):
        """
        Connects to the MCP server via SSE.
        """
        # We need to manually manage the context manager because we want to keep the session open
        # across multiple calls if possible, or we can just open-close per request (safer for MVP).
        # For simplicity and robustness in this MVP, let's just use a context manager wrapper
        # for every action.
        pass

    @asynccontextmanager
    async def session_context(self):
        """
        Provides a temporary session for a single operation/batch.
        """
        async with sse_client(self.url) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield session

    async def list_tools(self):
        async with self.session_context() as session:
            return await session.list_tools()

    async def call_tool(self, name: str, arguments: dict):
        async with self.session_context() as session:
            return await session.call_tool(name, arguments)
