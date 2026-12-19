"""Offline regression tests for the live cursor path. Never inject input."""

import json
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

from sharedpointer import channel, live, winio
from sharedpointer.broker import Broker, Frame, RegionPolicy
from sharedpointer.cursors import STYLES, sprite, style


class MotionTests(unittest.TestCase):
    def test_order_and_no_unbounded_lag(self):
        m = live.Motion((0, 10))
        m.feed(1, [(100, 10), (100, 110)])
        self.assertEqual(m.at(1), (0, 10))
        self.assertEqual(m.at((1 + m.until) * 0.5), (100, 10))
        self.assertEqual(m.at(1.1), (100, 110))
        for i in range(50):
            m.feed(2 + i * 0.001, [(0, 0), (0, 200), (400, 200)] * 50)
        self.assertEqual(m.at(2.15), (400, 200))
        m.feed(3, [(40, 50)], instant=True)
        self.assertEqual(m.at(3), (40, 50))

    def test_color_title_and_hotspot(self):
        colors = set()
        for agent in list(STYLES)[:12]:
            name, tint = style(agent, colors)
            self.assertNotIn(tint, colors)
            colors.add(tint)
            self.assertNotEqual(name, agent)
            for x in [False, True]:
                w, h, hx, hy, raw = sprite(name, tint, 192, x, not x)
                self.assertEqual(len(raw), w * h * 4)
                self.assertGreater(raw[(hy * w + hx) * 4 + 3], 150)
                self.assertEqual(raw[3], 0)
        self.assertEqual(style("Reader42")[0], "Reader42")
        self.assertEqual(style("front", paint=False)[0], "front")


class MockWindow:
    def __init__(self, exclude):
        self.h = 12345
        self.visible = False

    def put(self, shape, xy, alpha, clip):
        self.visible = True
        self.last = (xy, alpha)

    def close(self):
        self.visible = False
        self.h = None


class LifecycleTests(unittest.TestCase):
    target = dict(pid=32, hwnd=101, title="dedicated", x=0, y=0, width=720, height=560, dpi=144)

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.tmp = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=Path.cwd())))
        stack.enter_context(
            patch.multiple(
                live,
                Window=MockWindow,
                guard=lambda t: None,
                flush=lambda: None,
                messages=lambda: None,
                clean_source=lambda t, p: "exclude",
            )
        )
        self.match = stack.enter_context(patch.object(live, "matches", return_value=True))

    def wait(self, test):
        end = time.perf_counter() + 2
        while not test() and time.perf_counter() < end:
            time.sleep(0.01)
        self.assertTrue(test())

    def test_agent_not_request_or_connection(self):
        with live.Live(self.target, root=self.tmp) as layer:
            self.assertIn(layer.key, winio._live_capture)
            for i in range(20):
                layer.sent(["A", "B"][i % 2], str(i), [[(1, 2), (3, 4 + i)]], (100, 80))
            with self.assertRaises(RuntimeError):
                layer.sent("Bad", "q", [[(720, 30)]])
            self.wait(layer.inbox.empty)
        s = layer.stats
        self.assertTrue(s["closed"])
        self.assertNotIn(layer.key, winio._live_capture)
        self.assertEqual((s["submissions"], s["peak"]), (20, 2))
        self.assertEqual(s["agents"]["B"]["last"], (103, 103))
        self.assertNotEqual(s["agents"]["A"]["color"], s["agents"]["B"]["color"])
        log = [json.loads(x) for x in (self.tmp / "cursors.jsonl").read_text().splitlines()]
        self.assertEqual([e["request"] for e in log], list(map(str, range(20))))

    def test_autoclose_on_other_window(self):
        with self.assertRaisesRegex(RuntimeError, "foreground"):
            with live.Live(self.target, ready={"planform": (30, 90)}) as layer:
                self.match.return_value = False
                self.wait(lambda: not layer.thread.is_alive())
        self.assertTrue(layer.stats["closed"])
        self.assertNotIn(layer.key, winio._live_capture)

    def test_error_does_not_leave_pointer_windows(self):
        with self.assertRaisesRegex(RuntimeError, "cancelled"):
            with live.Live(self.target, ready={"A": (40, 40)}) as layer:
                raise RuntimeError("cancelled")
        self.assertTrue(layer.stats["closed"])
        self.assertNotIn(layer.key, winio._live_capture)

    def test_broker_notifies_only_valid_input(self):
        sent = []
        im = Image.new("RGB", (720, 560), "white")
        root = self.tmp / "session"
        regions = {"Blue": [0, 0, 0.95, 0.95]}

        def perform(a, b, role, request):
            sent.append((a, b, role, request))
            return 1.0, 1.01

        b = Broker(
            root,
            regions,
            RegionPolicy(regions, im.size),
            perform,
            lambda e: None,
            clock=lambda: 1.0,
            identified_input=True,
        )

        def invoke(number, method, args):
            key = "%024d" % number
            channel.atomic(
                root / "Blue" / (key + ".ask"), dict(method=method, args=args, stamp=1, deadline=2)
            )
            b.tick(Frame(1.0, im))
            return key

        invoke(1, "click", dict(token="fake", at=[0.3, 0.3]))
        self.assertFalse(sent)
        k = invoke(2, "observe", {})
        token = channel.read(root / "Blue" / (k + ".reply"))["token"]
        self.assertFalse(sent)
        valid = invoke(3, "click", dict(token=token, at=[0.3, 0.3]))
        self.assertEqual(sent, [((216, 168), (216, 168), "Blue", valid)])
        b.close()

    def test_no_displayed_move_on_failed_send_and_release_on_error(self):
        writer = object.__new__(winio.Writer)
        writer.metrics = (0, 0, 800, 600)
        writer.t = self.target
        writer.check = lambda g: None
        writer.lease = Mock()
        g = winio.Gesture((50, 50), (250, 150))
        notified = []
        with patch.object(winio, "emit_mouse", side_effect=RuntimeError("failed")):
            with self.assertRaises(RuntimeError):
                writer.mouse(g, 0, lambda *data: notified.append(data))
        self.assertEqual(notified, [])
        with patch.object(winio, "emit_mouse") as send:
            with self.assertRaises(RuntimeError):
                writer.mouse(g, 20, Mock(side_effect=RuntimeError("callback error")))
            self.assertEqual(send.call_args.args[0].mouse.flags, winio.UP)
            self.assertFalse(writer.pending)


if __name__ == "__main__":
    unittest.main()
