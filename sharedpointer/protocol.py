"""Small JSON-RPC transport shared by the three local MCP stdio servers."""

import json
import sys

from sharedpointer import __version__

PROTOCOL = "2025-06-18"
MAX_REQUEST = 12 * 1024 * 1024


def respond(request, server, tools, call):
    """Ignore notifications, and keep tool failures distinct from protocol errors."""
    if not isinstance(request, dict):
        return error(None, -32600, "Invalid request")
    if "id" not in request:
        return None
    ident = request["id"]
    if request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
        return error(ident, -32600, "Invalid request")
    method = request["method"]
    params = request.get("params", {})
    if not isinstance(params, dict):
        return error(ident, -32602, "Object parameters required")
    if method == "initialize":
        result = dict(
            protocolVersion=PROTOCOL,
            capabilities={"tools": {}},
            serverInfo=dict(name=server, version=__version__),
        )
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = dict(tools=tools)
    elif method == "tools/call":
        name = params.get("name")
        spec = next((item["inputSchema"] for item in tools if item["name"] == name), None)
        args = params.get("arguments", {})
        if spec is None:
            return error(ident, -32602, "Unknown tool")
        if not isinstance(args, dict) or not set(spec.get("required", [])) <= set(args) <= set(
            spec["properties"]
        ):
            return error(ident, -32602, "Invalid tool arguments")
        try:
            data = call(name, args)
        except Exception as exc:
            data = {"status": "error", "reason": str(exc)}
        data = data.copy()
        image = data.pop("jpeg", None)
        content = [dict(type="text", text=json.dumps(data, ensure_ascii=False))]
        if image:
            content.append(dict(type="image", data=image, mimeType="image/jpeg"))
        result = dict(
            content=content,
            structuredContent=data,
            isError=data.get("status") in {"unavailable", "rejected", "unknown", "error"},
        )
    else:
        return error(ident, -32601, "Method not found")
    return dict(jsonrpc="2.0", id=ident, result=result)


def error(ident, code, message):
    return dict(jsonrpc="2.0", id=ident, error=dict(code=code, message=message))


def serve(server, tools, call):
    stream = sys.stdin.buffer
    while line := stream.readline(MAX_REQUEST + 1):
        if len(line) > MAX_REQUEST:
            while line and not line.endswith(b"\n"):
                line = stream.readline(MAX_REQUEST + 1)
            reply = error(None, -32600, "Message too large")
        else:
            try:
                request = json.loads(line.decode("utf-8"))
            except (ValueError, RecursionError):
                reply = error(None, -32700, "Invalid JSON")
            else:
                reply = respond(request, server, tools, call)
        if reply is not None:
            print(json.dumps(reply, separators=(",", ":")), flush=True)
