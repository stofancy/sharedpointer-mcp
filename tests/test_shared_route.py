import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from PIL import Image

from sharedpointer import channel
from sharedpointer.broker import Broker, Frame, RegionPolicy
from sharedpointer.contract import check
from sharedpointer.endpoint import shared_schema


class SharedRouteTests(unittest.TestCase):
    def test_one_tool_set_requires_agent_id(self):
        tools = {tool["name"]: tool for tool in shared_schema()}
        self.assertEqual(set(tools), {"observe", "click", "drag", "input"})
        for tool in tools.values():
            self.assertIn("agent_id", tool["inputSchema"]["required"])

    def test_contract_check(self):
        self.assertEqual(check()["status"], "ok")

    def test_stdio_routes_two_agent_ids_to_one_broker(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as td:
            base = Path(td)
            root = base / "session"
            link = base / "runtime" / "regions.json"
            image = Image.new("RGB", (240, 120), "white")
            events = []
            roles = ["ALPHA", "BRAVO"]
            broker = Broker(
                root,
                roles,
                RegionPolicy({}, image.size),
                lambda a, b, r, k: (time.perf_counter(), time.perf_counter()),
                events.append,
            )
            channel.publish(root, roles, link)
            env = os.environ.copy()
            env["SHAREDPOINTER_HOME"] = str(base)
            proc = subprocess.Popen(
                [sys.executable, "-m", "sharedpointer.endpoint", "--shared"],
                cwd=Path.cwd(),
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
            replies = queue.Queue()
            threading.Thread(
                target=lambda: [replies.put(json.loads(line)) for line in proc.stdout],
                daemon=True,
            ).start()
            sequence = 0

            def rpc(method, params):
                nonlocal sequence
                sequence += 1
                proc.stdin.write(
                    json.dumps(
                        {"jsonrpc": "2.0", "id": sequence, "method": method, "params": params}
                    )
                    + "\n"
                )
                proc.stdin.flush()
                deadline = time.perf_counter() + 4
                while time.perf_counter() < deadline:
                    try:
                        reply = replies.get(timeout=0.02)
                    except queue.Empty:
                        broker.tick(Frame(time.perf_counter(), image))
                        continue
                    if reply.get("id") == sequence:
                        return reply
                self.fail(f"missing reply for {method}")

            try:
                rpc("initialize", {})
                listed = rpc("tools/list", {})["result"]["tools"]
                self.assertEqual({tool["name"] for tool in listed}, {"observe", "click", "drag", "input"})
                for role in roles:
                    data = rpc(
                        "tools/call",
                        {"name": "observe", "arguments": {"agent_id": role}},
                    )["result"]["structuredContent"]
                    self.assertEqual((data["role"], data["status"]), (role, "observed"))
            finally:
                proc.terminate()
                proc.wait(timeout=3)
                proc.stdin.close()
                proc.stdout.close()
                proc.stderr.close()
                broker.close()
