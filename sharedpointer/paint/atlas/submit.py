"""An independent stdio MCP client. Each invocation only handles one assigned role."""

import argparse
import base64
import json
import os
import subprocess
import sys
import time

from sharedpointer.channel import read
from sharedpointer.paint.atlas.gateway import digest, jobdir
from sharedpointer.paint.atlas.spec import ZONES, design


def short_layers(role):
    """Two visible passes per region. A quick end-to-end calibration receipt."""
    if role == "legends":
        return [[["blue", [[42, 147], [3029, 147]]]], [["ink", [[42, 1105], [3029, 1105]]]]]
    x, y, w, h = ZONES[role]
    cx = x + w // 2
    cy = y + h // 2
    r = min(w * 2 // 5, h * 2 // 5, 168)

    def trace(coords):
        return [[cx + round(a * r / 10), cy + round(b * r / 10)] for a, b in coords]

    outline = trace(
        [
            (10, 0),
            (6, -1),
            (3, -1),
            (-4, -8),
            (-6, -8),
            (-3, -1),
            (-7, -1),
            (-9, -4),
            (-10, -4),
            (-9, 0),
            (-10, 4),
            (-9, 4),
            (-7, 1),
            (-3, 1),
            (-6, 8),
            (-4, 8),
            (3, 1),
            (6, 1),
            (10, 0),
        ]
    )
    return [
        [["ink", outline]],
        [["blue", trace([(-8, 0), (7, 0)])], ["red", trace([(-4, -5), (-4, -3)])]],
    ]


def submit(job, role, mode, short=False):
    base = jobdir(job)
    box = base / "transport" / role
    if (box / "draw.json").exists():
        raise RuntimeError("a drawing is already queued; do not submit twice")
    process = subprocess.Popen(
        [sys.executable, "-m", "sharedpointer.paint.port", job, role, "--agent", role, "--atlas"],
        text=True,
        encoding="utf8",
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    def request(i, m, params):
        doc = dict(jsonrpc="2.0", method=m, params=params)
        if i is not None:
            doc["id"] = i
        print(json.dumps(doc, separators=(",", ":")), file=process.stdin, flush=True)
        if i is None:
            return
        msg = json.loads(process.stdout.readline())
        if msg.get("id") != i or "error" in msg:
            raise ValueError(str(msg.get("error", "wrong reply")))
        return msg["result"]

    def tool(i, name, args):
        began = time.time_ns()
        res = request(i, "tools/call", dict(name=name, arguments=args))
        content = res["content"]
        receipt = json.loads(content[0]["text"])
        if res.get("isError") or receipt["agent_id"] != role:
            raise RuntimeError(receipt)
        # A Windows venv can start python.exe through a separate launcher.
        if process.pid not in (receipt["endpoint_pid"], receipt["endpoint_parent_pid"]):
            raise RuntimeError("MCP endpoint is unrelated to the launched process")
        if len(content) > 1:
            (box / "observed.jpg").write_bytes(base64.b64decode(content[1]["data"]))
        with (box / "client.jsonl").open("a", encoding="utf8", buffering=1) as log:
            print(
                json.dumps(
                    dict(
                        tool=name,
                        agent_id=role,
                        client_pid=os.getpid(),
                        launcher_pid=process.pid,
                        endpoint_pid=receipt["endpoint_pid"],
                        began_ns=began,
                        finished_ns=time.time_ns(),
                        arguments_hash=digest(args),
                        receipt=receipt,
                    )
                ),
                file=log,
            )
        print(
            role,
            name,
            receipt["status"],
            "HWND",
            receipt["hwnd"],
            "request",
            receipt["request"],
            receipt.get("strokes", receipt.get("rectangle")),
            flush=True,
        )
        return receipt

    try:
        request(
            1,
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="agent-" + role, version="0.9.0"),
            ),
        )
        request(None, "notifications/initialized", {})
        if not {"observe", "draw"} <= {x["name"] for x in request(2, "tools/list", {})["tools"]}:
            raise RuntimeError("wrong endpoint")
        if mode != "draw":
            obs = tool(3, "observe", {})
            print(box / "before.png", flush=True)
            if mode == "observe":
                return
        else:
            obs = read(box / "observe.json")
        phases = short_layers(role) if short else [design(role, i) for i in [1, 2]]
        got = tool(4, "draw", dict(token=obs["token"], strokes=phases[0], details=phases[1]))
        if got["status"] != "queued" or got["digest"] != digest(phases):
            raise ValueError("unexpected reply")
        print("Queued. Only the Paint host may send the mouse input.", flush=True)
    finally:
        process.stdin.close()
        process.wait(timeout=10)
        process.stdout.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("role", choices=list(ZONES))
    p.add_argument("mode", choices=["observe", "draw", "both"], nargs="?", default="both")
    p.add_argument("--job", default="Flight12")
    p.add_argument("--short", action="store_true")
    a = p.parse_args()
    submit(a.job, a.role, a.mode, a.short)
