"""Checks the server with the official MCP client. python tests/check_mcp_client.py http://localhost:8841/api/mcp"""
import asyncio, json, sys
from pathlib import Path
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
async def main(url):
    e = json.loads((Path(__file__).parent.parent / "outputs/notes_entry.json").read_text("utf8"))
    async with streamable_http_client(url) as streams, ClientSession(streams[0], streams[1]) as s:
        await s.initialize(); print("tools:", [t.name for t in (await s.list_tools()).tools])
        for n in ("append_to_notes", "create_email_draft"):
            x = await s.call_tool(n, {"entry": e, "approval_token": "none"}); print(n, "without approval -> refused:", getattr(x, "isError", getattr(x, "is_error", None)), "|", x.content[0].text); assert getattr(x, "isError", getattr(x, "is_error", None))
asyncio.run(main(sys.argv[1]))
