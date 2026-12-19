"""A real stdio MCP client for one contributor. It never touches Paint directly."""

import base64
import importlib
import json
import os
import subprocess
import sys
import time

from sharedpointer.paint.geometry import Sheet, validate
from sharedpointer.paint.port import room


def plan(role, n):
    sheet = Sheet(role)
    artist = importlib.import_module("sharedpointer.paint." + role)
    getattr(artist, "stage" + str(n))(sheet)
    points = validate(role, sheet.ops)
    print("strokes", len(sheet.ops), "points", points, flush=True)
    return sheet.ops


def run(name, role, n, agent=None):
    paths = plan(role, n)
    if name == "check":
        return
    base = room(name)
    box = base / "transport" / role
    limit = time.perf_counter() + 230
    while not (base / "online").exists():
        if (base / "transport" / "closed").exists() or time.perf_counter() > limit:
            raise RuntimeError("session unavailable")
        time.sleep(0.12)
    rec = box / f"client-{n}.jsonl"
    with rec.open("x", encoding="utf8", buffering=1) as log:
        argv = [sys.executable, "-m", "sharedpointer.paint.port", name, role]
        if agent is not None:
            argv += ["--agent", agent]
        process = subprocess.Popen(
            argv,
            text=True,
            encoding="utf8",
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

        def send(i, m, p):
            doc = dict(jsonrpc="2.0", method=m, params=p)
            if i is not None:
                doc["id"] = i
            print(json.dumps(doc, separators=(",", ":")), file=process.stdin, flush=True)
            if i is None:
                return
            reply = json.loads(process.stdout.readline())
            if reply.get("id") != i or "error" in reply:
                raise RuntimeError(str(reply.get("error", "wrong reply")))
            return reply["result"]

        def call(i, tool, args):
            t = time.perf_counter()
            result = send(i, "tools/call", dict(name=tool, arguments=args))
            items = result["content"]
            r = json.loads(items[0]["text"])
            if len(items) > 1:
                (box / f"{n}-{tool}.jpg").write_bytes(base64.b64decode(items[1]["data"]))
            print(
                json.dumps(
                    dict(
                        client_pid=os.getpid(),
                        endpoint_pid=process.pid,
                        role=role,
                        job=name,
                        stage=n,
                        started=t,
                        received=time.perf_counter(),
                        tool=tool,
                        arguments=args,
                        receipt=r,
                    )
                ),
                file=log,
            )
            print(role, tool, r, flush=True)
            if result.get("isError"):
                raise RuntimeError("MCP declined, do not retry automatically")
            return r

        try:
            send(
                1,
                "initialize",
                dict(
                    protocolVersion="2025-06-18",
                    capabilities={},
                    clientInfo=dict(name="agent-" + role, version="1"),
                ),
            )
            send(None, "notifications/initialized", {})
            tools = send(2, "tools/list", {})
            if not {"observe", "draw"} <= {t["name"] for t in tools["tools"]}:
                raise RuntimeError("wrong server")
            r = call(3, "observe", {})
            if r["next_stage"] != n:
                raise RuntimeError("stage not expected")
            call(4, "draw", dict(token=r["token"], stage=n, strokes=paths))
        finally:
            process.stdin.close()
            process.wait(timeout=10)
            process.stdout.close()


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job")
    p.add_argument("role", choices=("plan", "elevations", "details", "editor"))
    p.add_argument("stage", type=int, choices=(1, 2))
    p.add_argument("--agent")
    args = p.parse_args()
    run(args.job, args.role, args.stage, args.agent)
