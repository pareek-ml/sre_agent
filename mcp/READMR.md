## MCP Servers

# Start all MCP servers
docker-compose up --build

# Stop all MCP servers
docker-compose down

# Creates 3 MCP servers:
1. Prometheus MCP: http://localhost:8000/sse
2. Loki MCP: http://localhost:8001/sse
3. Actions MCP: http://localhost:8002/sse

Runs directly from docker-compose.yml in root directory.

## Add MCP servers to MCP Server Manager

1. 