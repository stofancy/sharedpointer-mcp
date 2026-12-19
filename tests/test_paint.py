"""Paint transport and playback regressions. Never send desktop input."""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

from sharedpointer.paint import journal, replay, server
from sharedpointer.paint.desktop import HEIGHT, WIDTH
from sharedpointer.paint.ink import RGB
from sharedpointer.paint.journal import Journal, UnexpectedInk

HERE = Path(__file__).resolve().parent


class StubPen:
    """Only single vertices of synthetic test gestures, no GUI or operating-system calls."""

    def __init__(self, *_):
        self.paper = Image.new("RGB", (WIDTH, HEIGHT), "white")
        self.box = (0, 0, WIDTH, HEIGHT)
        self.t = dict(hwnd=111, pid=222)
        self.n = 0
        self.col = "ink"

    def prepare(self):
        pass

    def check(self):
        pass

    def park(self):
        pass

    def shot(self):
        return self.paper.copy()

    def colour(self, ink, _):
        self.col = ink

    def draw(self, paths):
        for path in paths:
            self.n += 1
            for xy in path:
                self.paper.putpixel(tuple(xy), RGB[self.col])


class StubJournal(Journal):
    def __init__(self, p, root):
        super().__init__(p, root, film=False, monitor=True)

    def finish(self, _):
        self.sync()
        self.record("save", journal.now())
        return dict(strokes=self.p.n, pixels=journal.rgbhash(self.p.paper))


class TestPlayback(unittest.TestCase):
    def test_panel_paths(self):
        from sharedpointer.paint.geometry import Sheet, validate

        p = Sheet("details")
        p.path("M 15 16 Q 55 17 98 24 C 111 20 121 37 153 65 Z", fill="light")
        self.assertGreater(validate("details", p.ops), 30)
        for bad in (
            [["ink", [(240, 1180), (1002, 1180)]]],
            [["ink", [(30, 1220)]]],
            [["unknown", [(99, 1200)]]],
        ):
            with self.assertRaises(ValueError):
                validate("details", bad)

    def test_stop_before_save(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            base = Path(tmp)
            p = StubPen()
            p.save = Mock(side_effect=AssertionError("save should never be attempted"))
            rec = Journal(p, base, False, monitor=True)
            try:
                rec.begin()
                rec.draw("plan", 1, "A", "ink", [[[101, 280], [120, 285]]], "one")
                rec.sync()
                rec.draw("plan", 1, "A", "blue", [[[120, 300], [125, 305]]], "one")
                p.paper.putpixel((740, 680), RGB["blue"])
                with self.assertRaises(UnexpectedInk):
                    rec.finish("test.png")
                p.save.assert_not_called()
                info = json.loads((base / "unexpected.json").read_text())
                self.assertEqual(
                    info,
                    dict(
                        first_stroke=2, last_stroke=2, outside_pixels=1, bbox=[740, 680, 741, 681]
                    ),
                )
            finally:
                rec.close()

    def test_one_confirmed_retry(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with (
                patch.object(
                    replay, "repeat", side_effect=[UnexpectedInk("mismatch"), "done"]
                ) as run,
                patch("builtins.input", return_value="R"),
            ):
                self.assertEqual(replay.replay("A", offer_retry=True), "done")
                self.assertEqual(run.call_count, 2)
                run.assert_called_with("A", False, False, True)
            for error, offer in [
                (UnexpectedInk("changed"), False),
                (UnexpectedInk("changed"), True),
                (RuntimeError("mouse moved"), True),
            ]:
                with (
                    patch.object(replay, "repeat", side_effect=error) as run,
                    patch("builtins.input", return_value="") as question,
                ):
                    with self.assertRaises(RuntimeError):
                        replay.replay("A", offer_retry=offer)
                    self.assertEqual(run.call_count, 1)
                    self.assertEqual(
                        question.call_count, int(offer and isinstance(error, UnexpectedInk))
                    )

    def test_identity_follows_agent_instead_of_connection(self):
        # Real MCP stdio roundtrips and journal, with the drawing device replaced by a fixture.
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            root = Path(tmp)
            paint = root / "paint"
            paint.mkdir()
            job = paint / "jobs" / "Test"

            def call(role, agent, name, **args):
                msg = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": dict(name=name, arguments=args),
                }
                proc = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "sharedpointer.paint.port",
                        "Test",
                        role,
                        "--agent",
                        agent,
                    ],
                    env=dict(os.environ, SHAREDPOINTER_HOME=str(root)),
                    text=True,
                    encoding="utf8",
                    input=json.dumps(msg) + "\n",
                    capture_output=True,
                    timeout=10,
                    check=True,
                )
                return json.loads(json.loads(proc.stdout)["result"]["content"][0]["text"])

            roles = {"plan": "Alice", "details": "Alice", "editor": "Ben", "elevations": "Ben"}
            with (
                patch.multiple(
                    server,
                    room=lambda _: job,
                    newdoc=lambda *_: None,
                    Pen=StubPen,
                    Journal=StubJournal,
                    Lease=contextlib.nullcontext,
                ),
                contextlib.redirect_stdout(io.StringIO()),
                ThreadPoolExecutor(max_workers=1) as pool,
            ):
                work = pool.submit(server.serve, "Test")
                try:
                    until = time.perf_counter() + 5
                    while not (job / "online").exists():
                        if work.done():
                            work.result()
                        if time.perf_counter() > until:
                            raise AssertionError("test broker not ready")
                        time.sleep(0.02)
                    for stage in (1, 2):
                        for role, agent in roles.items():
                            o = call(role, agent, "observe")
                            self.assertEqual(
                                (o["status"], o["agent_id"], o["next_stage"]),
                                ("observed", agent, stage),
                            )
                            x, y, _, _ = o["rectangle"]
                            payload = dict(
                                token=o["token"],
                                stage=stage,
                                strokes=[["blue", [[x + stage * 10, y + 8]]]],
                            )
                            if stage == 1 and role == "plan":
                                wrong = call(role, "Ben", "draw", **payload)
                                self.assertEqual(wrong["status"], "rejected")
                            result = call(role, agent, "draw", **payload)
                            self.assertEqual(
                                (result["status"], result["agent_id"]), ("drawn", agent)
                            )
                    work.result(timeout=6)
                finally:
                    if not work.done():
                        # Unblock the test host on assertion failure, without any desktop action.
                        server.now = lambda: float("inf")
                        try:
                            work.result(timeout=2)
                        except Exception:
                            pass
                        server.now = journal.now
            rows = [json.loads(r) for r in (job / "actions.jsonl").read_text().splitlines()]
            agents = [a["agent_id"] for a in rows if a["op"] == "lines"]
            self.assertEqual(agents, ["Alice", "Alice", "Ben", "Ben"] * 2)
            self.assertEqual(len({a["role"] for a in rows if a["op"] == "lines"}), 4)
            self.assertEqual(len(set(agents)), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
