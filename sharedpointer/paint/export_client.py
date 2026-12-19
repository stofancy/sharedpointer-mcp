"""Use the same job-bound stdio MCP endpoint as an Agent. No desktop control."""

import argparse
import json
import subprocess
import sys


def request_video(job, mode="smooth", duration=46, fps=None, atlas=True):
    args = [sys.executable, "-m", "sharedpointer.paint.port", job, "mast" if atlas else "plan"]
    if atlas:
        args += ["--atlas"]
    values = dict(mode=mode, duration_seconds=duration)
    if fps is not None:
        values["fps"] = fps
    with subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf8",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as p:

        def call(n, method, **params):
            q = dict(jsonrpc="2.0", method=method, params=params)
            if n:
                q["id"] = n
            print(json.dumps(q), file=p.stdin, flush=True)
            if not n:
                return
            reply = json.loads(p.stdout.readline())
            if "error" in reply or reply.get("id") != n:
                raise ValueError(reply.get("error"))
            return reply["result"]

        try:
            call(
                1,
                "initialize",
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="sharedpointer-export", version="0.9"),
            )
            call(None, "notifications/initialized")
            tools = call(2, "tools/list")
            if "export_video" not in {tool["name"] for tool in tools["tools"]}:
                raise ValueError("Missing export_video")
            print("MCP export_video", job, mode, flush=True)
            msg = call(3, "tools/call", name="export_video", arguments=values)
            val = msg["structuredContent"]
            if msg["isError"]:
                raise ValueError(val["reason"])
            return val
        finally:
            p.stdin.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job")
    p.add_argument("mode", choices=["live", "smooth"], nargs="?", default="smooth")
    p.add_argument("--duration", type=int, default=46)
    p.add_argument("--fps", type=int)
    p.add_argument("--classic", action="store_true")
    a = p.parse_args()
    print(
        json.dumps(
            request_video(a.job, a.mode, a.duration, a.fps, not a.classic), ensure_ascii=False
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
