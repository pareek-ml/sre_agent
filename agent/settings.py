import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROM_MCP_URL: str = os.getenv("PROM_MCP_URL", "http://prom-mcp:8000/sse")
    LOKI_MCP_URL: str = os.getenv("LOKI_MCP_URL", "http://loki-mcp:8000/sse")
    ACTIONS_MCP_URL: str = os.getenv("ACTIONS_MCP_URL", "http://actions-mcp:8000/sse")

    class Config:
        env_file = ".env"


settings = Settings()
