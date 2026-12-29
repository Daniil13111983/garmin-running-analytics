"""Exercise the actual MCP protocol locally without a model or API key."""
import asyncio
import json
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def query(args, name, requests):
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).with_name("mcp_demo.py")), *args],
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        tools = await client.list_tools()
        if name not in {tool.name for tool in tools.tools}:
            raise RuntimeError("Unexpected tool set")
        results = []
        for request in requests:
            reply = await client.call_tool(name, request)
            if reply.isError:
                raise RuntimeError(reply.content[0].text)
            results.append(json.loads(reply.content[0].text))
        return results


async def run_demo():
    return await query(["--demo"], "compare_runs",
                       [{"metric": "hr", "target": target} for target in (135, 160)])


async def fetch_summary():
    return await query([], "get_run_summary", [{}])


async def run_audit():
    return await query([], "get_fit_audit", [{"slope": slope} for slope in (1, 1.5, 2)])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    command = run_demo if args.demo else run_audit if args.audit else fetch_summary
    print(json.dumps(asyncio.run(command()), indent=2))
