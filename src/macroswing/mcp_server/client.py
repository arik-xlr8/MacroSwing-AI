"""Actual initialized stdio MCP client; never substitutes local function calls."""

import json
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class ToolError(RuntimeError):
    pass


class ResearchClient:
    def __init__(self, session, initialization, tools):
        self.session = session
        self.initialization = initialization.model_dump(mode="json")
        self.tools = {t.name: t.model_dump(mode="json") for t in tools.tools}

    async def call(self, name, arguments):
        if name not in self.tools:
            raise ToolError("unknown MCP tool")
        result = await self.session.call_tool(name, arguments)
        if result.isError:
            raise ToolError("; ".join(c.text for c in result.content if c.type == "text"))
        value = result.structuredContent
        if value is None:
            value = json.loads(next(c.text for c in result.content if c.type == "text"))
        return value


@asynccontextmanager
async def connect(root: Path, timeout=30):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "macroswing.mcp_server.server", "--root", str(root.resolve())],
        cwd=str(root.resolve()),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(
            read, write, read_timeout_seconds=timedelta(seconds=timeout)
        ) as session:
            initialized = await session.initialize()
            tools = await session.list_tools()
            yield ResearchClient(session, initialized, tools)
