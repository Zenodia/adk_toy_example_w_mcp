import argparse
import json
import os
from typing import Optional

from dotenv import load_dotenv
from fastmcp import Client, FastMCP
from fastmcp.client.transports import StreamableHttpTransport

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_N8N_URL = os.environ.get("N8N_INSTANCE_URL", "")
_N8N_TOKEN = os.environ.get("N8N_MCP_TOKEN", "")
_MCP_HOST = os.environ.get("N8N_MCP_HOST", "127.0.0.1")
_MCP_PORT = int(os.environ.get("N8N_MCP_PORT", "4300"))
_MCP_PATH = os.environ.get("N8N_MCP_PATH", "/mcp")

mcp = FastMCP("n8nMCP")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _n8n_client() -> Client:
    """Build a fastmcp Client pointed at the remote n8n MCP endpoint."""
    if not _N8N_URL:
        raise RuntimeError("N8N_INSTANCE_URL is not set")
    headers = {}
    if _N8N_TOKEN:
        headers["Authorization"] = f"Bearer {_N8N_TOKEN}"
    return Client(transport=StreamableHttpTransport(_N8N_URL, headers=headers))


def _content_to_text(content) -> str:
    if not content:
        return ""
    parts = []
    for item in content:
        text = getattr(item, "text", None)
        parts.append(text if text is not None else str(item))
    return "\n".join(parts)


# ===========================================================================
# Tools
# ===========================================================================

@mcp.tool()
async def list_n8n_tools() -> str:
    """List all tools exposed by the remote n8n MCP server.

    Returns:
        JSON array of {name, description, input_schema} for every n8n tool.
    """
    try:
        async with _n8n_client() as client:
            tools = await client.list_tools()
        payload = [
            {
                "name": getattr(t, "name", ""),
                "description": getattr(t, "description", "") or "",
                "input_schema": getattr(t, "inputSchema", None)
                or getattr(t, "input_schema", None),
            }
            for t in tools
        ]
        return json.dumps(payload, indent=2, default=str)
    except Exception as ex:
        return f"Error: {type(ex).__name__}: {ex}"


@mcp.tool()
async def call_n8n_tool(tool_name: str, arguments: Optional[str] = None) -> str:
    """Invoke any tool on the remote n8n MCP server by name.

    Args:
        tool_name: Name of an n8n MCP tool (use list_n8n_tools to discover).
        arguments: JSON-encoded object of arguments for the tool. Optional.

    Returns:
        The textual content returned by the remote tool, or an error message.
    """
    try:
        args: dict = {}
        if arguments:
            args = json.loads(arguments)
            if not isinstance(args, dict):
                return "Error: 'arguments' must be a JSON object."
        async with _n8n_client() as client:
            result = await client.call_tool(tool_name, args)
        return _content_to_text(result.content) or "(no content)"
    except json.JSONDecodeError as ex:
        return f"Error: invalid JSON in 'arguments': {ex}"
    except Exception as ex:
        return f"Error: {type(ex).__name__}: {ex}"


@mcp.tool()
async def n8n_health() -> str:
    """Check that the remote n8n MCP endpoint is reachable.

    Returns:
        JSON status with tool count, or an error message.
    """
    try:
        async with _n8n_client() as client:
            tools = await client.list_tools()
        return json.dumps(
            {"status": "ok", "url": _N8N_URL, "tool_count": len(tools)},
            indent=2,
        )
    except Exception as ex:
        return json.dumps(
            {"status": "error", "url": _N8N_URL, "error": f"{type(ex).__name__}: {ex}"},
            indent=2,
        )


# ===========================================================================
# Entry point
# ===========================================================================

def _parse_args():
    parser = argparse.ArgumentParser(description="n8n MCP Server (FastMCP wrapper)")
    parser.add_argument("--host", default=_MCP_HOST, help=f"Bind host (default: {_MCP_HOST})")
    parser.add_argument("--port", type=int, default=_MCP_PORT, help=f"Bind port (default: {_MCP_PORT})")
    parser.add_argument("--path", default=_MCP_PATH, help=f"URL path (default: {_MCP_PATH})")
    parser.add_argument("--n8n-url", default=_N8N_URL, help="Remote n8n MCP URL")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()

    # Override env-driven defaults if --n8n-url was passed explicitly.
    if args.n8n_url:
        _N8N_URL = args.n8n_url

    print("[MCP] n8n FastMCP wrapper")
    print(f"[MCP] n8n URL : {_N8N_URL or '(not set)'}")
    print(f"[MCP] Listen  : http://{args.host}:{args.port}{args.path}")

    mcp.run(
        transport="streamable-http",
        host=args.host,
        port=args.port,
        path=args.path,
        log_level="debug",
    )
