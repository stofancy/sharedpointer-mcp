"""Offline regression tests. No game, desktop access, MCP server or model needed."""

import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from sharedpointer import channel
from sharedpointer.broker import Broker, Frame, RegionPolicy


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "boxes"
        self.im = Image.new("RGB", (800, 300))
        self.calls = []
        self.events = []
        self.now = 5.0
        regions = {"A": [0, 0, 0.31, 1], "B": [0.34, 0, 0.65, 1], "C": [0.69, 0, 1, 1]}
        policy = RegionPolicy(regions, self.im.size)
        self.h = Broker(
            self.root,
            regions,
            policy,
            self.perform,
            self.events.append,
            ttl=2,
            clock=lambda: self.now,
        )
        self.tokens = {}
        for r in "ABC":
            self.observe(r)

    def observe(self, r):
        rid = self.submit(r, "observe", {})
        self.tick()
        self.tokens[r] = self.result(r, rid)["token"]

    def perform(self, a, b, role, request):
        self.calls.append((a, b))
        self.now += 0.002
        return self.now - 0.002, self.now

    def submit(self, r, name="drag", args=None):
        rid = secrets.token_hex(12)
        if args is None:
            x = {"A": 0.1, "B": 0.4, "C": 0.75}[r]
            args = dict(token=self.tokens[r], start=[x, 0.3], end=[x + 0.05, 0.7])
        channel.atomic(
            self.root / r / (rid + ".ask"),
            dict(method=name, args=args, stamp=self.now, deadline=self.now + 5),
        )
        return rid

    def result(self, r, rid):
        return channel.read(self.root / r / (rid + ".reply"))

    def tick(self, dt=0.01, im=None):
        self.now += dt
        self.h.tick(Frame(self.now, im or self.im))

    def test_no_barrier(self):
        self.submit("A")
        self.tick()
        self.assertEqual(len(self.calls), 1)
        self.assertIn("A", self.h.pending)
        self.submit("C")
        self.tick()
        self.assertEqual(set(self.h.pending), {"A", "C"})
        self.assertEqual(len(self.calls), 2)
        self.tick(0.1)
        self.assertFalse(self.h.pending)

    def test_busy_client_does_not_block_other_clients(self):
        self.submit("A")
        for _ in range(6):
            self.submit("A")
        self.submit("B")
        self.submit("C")
        for _ in range(3):
            self.tick()
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(set(self.h.pending), {"A", "B", "C"})
        self.assertEqual(len([e for e in self.events if e["event"] == "busy"]), 6)

    def test_replay(self):
        rid = self.submit("A")
        self.tick()
        self.tick(0.2)
        self.assertEqual(self.result("A", rid)["status"], "sent")
        bad = self.submit("A")
        self.tick()
        self.assertEqual(self.result("A", bad)["status"], "rejected")
        self.assertEqual(len(self.calls), 1)

    def test_generic_input_sequence(self):
        events = []
        self.h.perform_input = lambda value, role, request: (events.append(value) or (self.now, self.now + 0.002))
        rid = self.submit(
            "A", "input", dict(
                token=self.tokens["A"],
                events=[
                    {"kind": "click", "at": [0.1, 0.3], "button": "left"},
                    {"kind": "key", "key": "P", "modifiers": ["CTRL"]},
                    {"kind": "text", "text": "RX-78-2"},
                ],
            )
        )
        self.tick()
        self.tick(0.2)
        self.assertEqual(len(events), 1)
        self.assertEqual(self.result("A", rid)["status"], "sent")

    def test_scope(self):
        self.submit("B", "click", dict(token=self.tokens["B"], at=[0.1, 0.3]))
        self.submit("C", "click", dict(token=self.tokens["A"], at=[0.75, 0.3]))
        self.submit("A", "drag", dict(token=self.tokens["A"], start=[0.15, 0.3], end=[0.5, 0.5]))
        self.tick()
        self.assertFalse(self.calls)

    def test_cancel_and_expire(self):
        rid = self.submit("A")
        channel.atomic(self.root / "A" / (rid + ".cancel"), {})
        self.tick()
        self.submit("B")
        self.tick(1.1)
        self.tick(1.2)
        self.submit("C")
        self.tick()
        self.assertFalse(self.calls)

    def test_reject_source_change_allow_unrelated(self):
        for role in "ABC":
            self.submit(role)
        im = self.im.copy()
        im.paste("white", (50, 75, 96, 115))
        self.tick(im=im)
        self.tick(im=im)
        self.assertEqual(set(self.h.pending), {"B", "C"})

    def test_bad_scope(self):
        with self.assertRaises(ValueError):
            RegionPolicy({"A": [0, 0, 0.6, 1], "B": [0.5, 0, 0.9, 1]}, self.im.size)

    def test_wrong_window_session(self):
        token = self.tokens["A"]
        self.observe("A")
        self.submit("A", "click", dict(token=token, at=[0.10, 0.31]))
        self.tick()
        self.assertFalse(self.calls)

    def test_windows_names(self):
        for roles in [["A", "a"], ["closed"], [".."], ["CON"], ["LPT1"]]:
            with self.assertRaises(ValueError):
                channel.create(self.root.parent / "bad", roles)

    def test_pending_does_not_hang_followers(self):
        self.h.policy.verify = lambda p, f, elapsed: None
        self.submit("B")
        self.tick()
        self.submit("C")
        self.tick()
        self.submit("A")
        self.tick()
        self.assertEqual(len(self.calls), 3)
        self.tick(0.51)
        self.assertFalse(self.h.busy)
        self.assertEqual(sum(e.get("status") == "unknown" for e in self.events), 3)

    def test_refresh_when_one_client_changes_another_panel(self):
        self.submit("A")
        self.submit("C")
        self.tick()
        self.assertEqual(len(self.calls), 1)
        im = self.im.copy()
        im.paste("red", (580, 70, 610, 115))
        self.tick(im=im)
        self.assertEqual(len(self.calls), 1)
        self.assertIn("A", self.h.pending)
        self.assertEqual(next(e["status"] for e in self.events if e.get("reason")), "rejected")

    def test_slow_capture_drops_expired_action(self):
        rid = self.submit("C")
        self.now += 2
        self.h.tick(Frame(self.now - 0.2, self.im))
        self.assertFalse(self.calls)
        self.assertEqual(self.result("C", rid)["status"], "rejected")

    def test_old_frame_does_not_authorize_second_gesture(self):
        self.submit("A")
        self.submit("B")
        frame = Frame(self.now, self.im)
        self.h.tick(frame)
        self.h.tick(frame)
        self.assertEqual(len(self.calls), 1)
        self.tick()
        self.assertEqual(len(self.calls), 2)

    def test_interrupted_gesture_is_not_rejected_or_repeated(self):
        rid = self.submit("A")
        other = self.submit("B")
        with patch.object(self.h, "perform", side_effect=OSError("partial write")) as writer:
            with self.assertRaisesRegex(RuntimeError, "gesture interrupted"):
                self.tick()
            self.h.close()
            writer.assert_called_once()
        self.assertEqual(self.result("A", rid)["status"], "unknown")
        self.assertEqual(self.result("B", other)["status"], "rejected")

    def test_timeout_never_resubmits(self):
        box = self.root / "A"
        reply = channel.exchange(box, "click", {}, timeout=0)
        self.assertEqual(reply["status"], "unknown")
        self.assertTrue((box / (reply["request"] + ".cancel")).exists())
        self.assertEqual(len(list(box.glob("*.ask"))), 1)
        self.assertEqual(channel.exchange(box, "observe", {}, timeout=0)["status"], "unavailable")

    def test_close_before_receipt(self):
        rid = self.submit("B")
        self.tick()
        self.h.close()
        self.assertEqual(self.result("B", rid)["status"], "unknown")
        self.assertEqual(len(self.calls), 1)

    def test_region_recording_and_compact_replay(self):
        from sharedpointer import region_tape as tape

        target = dict(width=800, height=300, dpi=192, title="Test document")
        trace = self.root.parent / "steps.jsonl"
        policy = tape.Recorder(
            trace, {"A": [0, 0, 0.31, 1], "C": [0.69, 0, 1, 1]}, target, 20, self.events.append
        )
        self.h.policy = policy
        self.h.record = policy.record
        for r in ("A", "C"):
            self.submit(r)
            self.tick()
            self.tick(0.15)
        policy.finish(True)
        commands, ms = tape.inspect(trace, target)
        self.assertEqual([x["role"] for x in commands], ["A", "C"])
        self.assertEqual(ms, 20)
        with self.assertRaises(RuntimeError):
            tape.inspect(trace, dict(target, title="Other"))
        with patch.multiple(
            "sharedpointer.winio",
            Lease=unittest.mock.DEFAULT,
            Capture=unittest.mock.DEFAULT,
            Writer=unittest.mock.DEFAULT,
            guard=unittest.mock.DEFAULT,
            cursor=unittest.mock.DEFAULT,
            unlocked_mouse=unittest.mock.DEFAULT,
        ) as mock:
            mock["Lease"].return_value.__enter__.return_value.last = None
            mock["Capture"].return_value.__enter__.return_value.grab.return_value = self.im
            mock["cursor"].return_value = (1, 1)
            mock["unlocked_mouse"].return_value = True
            with patch.object(tape.time, "sleep", side_effect=AssertionError("idle delay")):
                tape.play(trace, target)
            self.assertEqual(mock["Writer"].return_value.mouse.call_count, 2)
            mock["Capture"].return_value.__enter__.return_value.grab.return_value = Image.new(
                "RGB", self.im.size, "white"
            )
            with (
                patch("sharedpointer.winio.now", side_effect=[0, 3]),
                self.assertRaises(RuntimeError),
            ):
                tape.play(trace, target)
            self.assertEqual(mock["Writer"].return_value.mouse.call_count, 2)
        trace.write_text(trace.read_text().replace('"complete":true', '"complete":false'))
        with self.assertRaises(RuntimeError):
            tape.inspect(trace, target)


class Client:
    def __init__(self, base, role):
        self.p = subprocess.Popen(
            [sys.executable, "-m", "sharedpointer.endpoint", "--region", role],
            env=dict(os.environ, SHAREDPOINTER_HOME=str(base)),
            text=True,
            encoding="utf8",
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        self.i = 0

    def send(self, name, args):
        self.i += 1
        print(
            json.dumps(dict(jsonrpc="2.0", id=self.i, method=name, params=args)),
            file=self.p.stdin,
            flush=True,
        )

    def read(self):
        d = json.loads(self.p.stdout.readline())
        if d["id"] != self.i:
            raise ValueError("crossed replies")
        return d["result"]

    def call(self, name, **args):
        self.send("tools/call", dict(name=name, arguments=args))

    def receipt(self):
        return json.loads(self.read()["content"][0]["text"])

    def close(self):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.p.terminate()
            self.p.wait()
        self.p.stdout.close()


class Integration(unittest.TestCase):
    def test_three_stdio_clients(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as td:
            base = Path(td)
            link = base / "runtime" / "regions.json"
            roles = {"A": [0, 0, 0.31, 1], "B": [0.34, 0, 0.65, 1], "C": [0.69, 0, 1, 1]}
            im = Image.new("RGB", (800, 300))
            log = []
            gestures = []

            def perform(a, b, role, request):
                gestures.append((a, b))
                return time.perf_counter(), time.perf_counter()

            h = Broker(base / "transport", roles, RegionPolicy(roles, im.size), perform, log.append)
            cs = {}

            def finish(n):
                end = time.perf_counter() + 4
                while sum(e["event"] == "reply" for e in log) < n and time.perf_counter() < end:
                    h.tick(Frame(time.perf_counter(), im))
                    time.sleep(0.01)
                self.assertEqual(sum(e["event"] == "reply" for e in log), n)

            try:
                for r in roles:
                    c = cs[r] = Client(base, r)
                    c.send("initialize", {})
                    self.assertEqual(set(c.read()["capabilities"]), {"tools", "resources"})
                    c.send("resources/list", {})
                    (entry,) = c.read()["resources"]
                    self.assertNotIn("text", entry)
                    self.assertEqual(entry["uri"], "sharedpointer://guides/scheduling")
                    c.send("resources/read", {"uri": entry["uri"]})
                    self.assertIn("shared controls", c.read()["contents"][0]["text"])
                    c.send("tools/list", {})
                    self.assertEqual(
                        [x["name"] for x in c.read()["tools"]], ["observe", "drag", "click", "input"]
                    )
                    c.call("observe")
                    self.assertTrue(c.read()["isError"])
                channel.publish(h.root, roles, link)
                for c in cs.values():
                    c.call("observe")
                finish(3)
                snapshots = {r: c.receipt() for r, c in cs.items()}
                for r, x in [("A", 0.1), ("C", 0.8)]:
                    cs[r].call("drag", token=snapshots[r]["token"], start=[x, 0.3], end=[x, 0.6])
                finish(5)
                self.assertEqual(len(gestures), 2)
                for r in ["A", "C"]:
                    receipt = cs[r].receipt()
                    self.assertEqual(receipt["role"], r)
                    self.assertEqual(receipt["status"], "sent")
                cs["A"].call("click", token=snapshots["A"]["token"], at=[0.1, 0.3])
                cs["B"].call("click", token=snapshots["B"]["token"], at=[0.4, 0.2])
                finish(7)
                self.assertEqual(cs["A"].receipt()["status"], "rejected")
                self.assertEqual(cs["B"].receipt()["status"], "sent")
                self.assertEqual(len(gestures), 3)
                channel.publish(h.root, [], link)
                cs["A"].call("observe")
                self.assertTrue(cs["A"].read()["isError"])
            finally:
                h.close()
                for c in cs.values():
                    c.close()


if __name__ == "__main__":
    unittest.main()
