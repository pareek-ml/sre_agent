
import asyncio
from mcp.client.sse import sse_client
from mcp.client.session import ClientSession
import sys

async def check_server(name, url):
    print(f"Checking {name} at {url}...")
    try:
        async with sse_client(url) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools = await session.list_tools()
                print(f"✅ {name} Connected! Found {len(tools.tools)} tools:")
                for tool in tools.tools:
                    print(f"  - {tool.name}: {tool.description}")
                return True
    except Exception as e:
        print(f"❌ {name} Failed: {e}")
        return False

async def main():
    results = []
    results.append(await check_server("Prometheus MCP", "http://localhost:8002/sse"))
    results.append(await check_server("Loki MCP", "http://localhost:8003/sse"))
    results.append(await check_server("Actions MCP", "http://localhost:8004/sse"))
    
    if all(results):
        print("\nAll MCP servers are healthy! 🚀")
        sys.exit(0)
    else:
        print("\nSome MCP servers failed.")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
