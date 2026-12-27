"""Run only from the wizard in an isolated uv environment with the MCP SDK."""
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(tool, command, *args):
    server = StdioServerParameters(command=command, args=list(args), env=dict(os.environ))
    async with asyncio.timeout(100), stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()
        result = await client.call_tool(tool, {})
        if result.isError:
            return False
        text = ''.join(item.text for item in result.content if item.type == 'text').strip()
        if tool == 'get_scene_info':
            return bool(text) and not text.lower().startswith(('error', 'failed', 'could not'))
        data = result.structuredContent or json.loads(text)
        if tool == 'check_openscad' and not data.get('installed'):
            return False
        version = data.get('version')
        if version and version != 'Unknown':
            print('Connected version', version)
            return True
        return False


if __name__ == '__main__':
    sys.exit(0 if asyncio.run(check(*sys.argv[1:])) else 1)
