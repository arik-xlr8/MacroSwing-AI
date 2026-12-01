"""Official MCP SDK stdio server. stdout is reserved for protocol messages."""

import argparse
import asyncio
import json
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import CallToolResult, TextContent, Tool

from macroswing.mcp_server.catalog import TOOLS, ResearchTools, ToolArgs


async def serve(root):
    catalog = ResearchTools(root)
    server = Server("macroswing-research")

    @server.list_tools()
    async def list_tools():
        return [
            Tool(name=name, description=description, inputSchema=ToolArgs.model_json_schema())
            for name, description in TOOLS.items()
        ]

    @server.call_tool()
    async def call_tool(name, arguments):
        try:
            value = catalog.call(name, arguments or {})
            return CallToolResult(
                content=[
                    TextContent(
                        type="text", text=json.dumps(value, ensure_ascii=False, allow_nan=False)
                    )
                ],
                structuredContent=value,
            )
        except (ValueError, KeyError, FileNotFoundError) as exc:
            # No credential-bearing network exceptions or arbitrary paths are returned.
            return CallToolResult(
                isError=True,
                content=[TextContent(type="text", text=f"{type(exc).__name__}: {str(exc)[:300]}")],
            )

    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    args = parser.parse_args()
    asyncio.run(serve(args.root.resolve()))


if __name__ == "__main__":
    main()
