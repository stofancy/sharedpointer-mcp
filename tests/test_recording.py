"""Real stdio clients and MP4 encoding. Windows capture and the physical writer stay offline."""

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import DEFAULT, patch

from PIL import Image

from sharedpointer import channel, media, recording, region_tape, video
from sharedpointer.broker import Broker, Frame
from tests.test_broker import Client

TARGET = dict(width=600, height=240, dpi=144, title="Fixture", pid=8, hwnd=21)
ROLES = {"Inbox": [0, 0, 0.32, 1], "Review": [0.34, 0, 0.65, 1], "Store": [0.68, 0, 1, 1]}


def session(base):
    """Three independent endpoints. Each click, drag and click changes the shared fixture."""
    path = base / "steps.jsonl"
    im = Image.new("RGB", (600, 240), "white")
    snapshots, events, clients = [], [], {}
    policy = region_tape.Recorder(path, ROLES, TARGET, 20, events.append, video=True)

    def write(a, b, role, request):
        snapshots.append(im.copy())
        x, y = b
        im.paste("navy", (x - 12, y - 12, x + 12, y + 12))
        return time.perf_counter(), time.perf_counter()

    broker = Broker(base / "boxes", ROLES, policy, write, policy.record)
    clean = False
    try:
        channel.publish(broker.root, ROLES, base / "runtime" / "regions.json")
        for role in ROLES:
            client = clients[role] = Client(base, role)
            client.send("initialize", {})
            client.read()
        tokens = {}
        for turn in range(4):
            for x, (role, client) in zip([0.16, 0.5, 0.84], clients.items()):
                if turn == 0:
                    client.call("observe")
                elif turn == 2:
                    client.call("drag", token=tokens[role], start=[x, 0.24], end=[x + 0.07, 0.54])
                else:
                    client.call("click", token=tokens[role], at=[x, 0.24 * turn])
            until = time.perf_counter() + 4
            while sum(e["event"] == "reply" for e in events) < len(ROLES) * (turn + 1):
                if time.perf_counter() >= until:
                    raise TimeoutError("missing reply")
                broker.tick(Frame(time.perf_counter(), im.copy()))
                time.sleep(0.005)
            for role, client in clients.items():
                reply = client.receipt()
                if reply["role"] != role or reply["status"] != ("sent" if turn else "observed"):
                    raise RuntimeError("incorrect or crossed reply")
                tokens[role] = reply["token"]
        clean = True
    finally:
        broker.close()
        policy.finish(clean)
        for client in clients.values():
            client.close()
    return path, snapshots


class RecordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(dir=Path.cwd())
        cls.addClassCleanup(tmp.cleanup)
        cls.path, cls.snapshots = session(Path(tmp.name))

    def test_exact_dispatch_order_during_replay(self):
        _, acts, _ = region_tape.load(self.path)
        self.assertEqual(len(acts), 9)
        self.assertEqual({a["role"] for a in acts}, set(ROLES))
        with (
            patch.multiple(
                "sharedpointer.winio",
                Lease=DEFAULT,
                Capture=DEFAULT,
                Writer=DEFAULT,
                guard=DEFAULT,
                cursor=DEFAULT,
                unlocked_mouse=DEFAULT,
            ) as m,
            patch("sharedpointer.live.rendering") as rendering,
            patch("sharedpointer.foreground.current", return_value=TARGET),
            patch.object(region_tape.time, "sleep", side_effect=AssertionError("idle gap")),
        ):
            m["Capture"].return_value.__enter__.return_value.grab.side_effect = self.snapshots
            m["Lease"].return_value.__enter__.return_value.last = None
            m["cursor"].return_value = (0, 0)
            m["unlocked_mouse"].return_value = True
            writer = m["Writer"].return_value
            writer.mouse.side_effect = lambda g, ms, notify: notify([g.start, g.end], "move")
            call = recording.bind(self.path, (8, 21), live=True)
            self.assertEqual(call("replay", {})["gestures"], 9)
            with self.assertRaisesRegex(RuntimeError, "not armed"):
                call("replay", {})
            notified = rendering.return_value.__enter__.return_value.sent.call_args_list
            self.assertEqual(
                [c.args[:2] for c in notified], [(a["role"], a["request"]) for a in acts]
            )
            self.assertEqual(
                [c.args[1] for c in writer.mouse.call_args_list],
                [20 if a["method"] == "drag" else 0 for a in acts],
            )

    def test_no_replay_without_binding(self):
        self.assertNotIn("replay", [t["name"] for t in recording.tools()])
        with self.assertRaisesRegex(RuntimeError, "not armed"):
            recording.bind(self.path)("replay", {})
        with patch("sharedpointer.foreground.current", return_value=TARGET):
            with self.assertRaisesRegex(RuntimeError, "wrong foreground"):
                recording.bind(self.path, (8, 22))("replay", {})

    def test_one_missing_receipt_blocks_input_even_with_a_complete_footer(self):
        partial = self.path.with_name("partial.jsonl")
        rows = self.path.read_text().splitlines()
        del rows[next(i for i, line in enumerate(rows) if json.loads(line)["event"] == "receipt")]
        partial.write_text("\n".join(rows))
        info = recording.bind(partial, (8, 21))("inspect_recording", {})
        self.assertEqual((info["status"], info["missing_receipts"]), ("incomplete", 1))
        self.assertFalse(info["replay_enabled"])
        with patch("sharedpointer.winio.Lease", side_effect=AssertionError("must not take mouse")):
            with self.assertRaisesRegex(RuntimeError, "incomplete recording"):
                region_tape.play(partial, TARGET)

    def test_action_only_legacy_tape_replays_but_cannot_make_a_movie(self):
        legacy = self.path.with_name("old.jsonl")
        rows = [json.loads(line) for line in self.path.read_text().splitlines()]
        for row in rows:
            row.pop("sample_sha256", None)
        rows[0].pop("video")
        legacy.write_text("\n".join(map(json.dumps, rows)))
        self.assertEqual(len(region_tape.inspect(legacy, TARGET)[0]), 9)
        with self.assertRaisesRegex(ValueError, "No window samples"):
            video.export(legacy)

    def test_track_anchors_and_tampered_sample(self):
        header, actions, footer = region_tape.load(self.path)
        starts, paths = video.tracks(actions, 110)
        for i, action in enumerate(actions):
            track = paths[action["role"]]
            self.assertEqual(video.position(track, starts[i]), action["start"])
            self.assertEqual(video.position(track, (starts + [110])[i + 1] - 1), action["end"])
        actions[0]["sample_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "sample changed"):
            next(video.render(self.path, (header, actions, footer), (600, 240), 120, 10))

    def test_export_over_stdio(self):
        try:
            media.ffmpeg()
        except ValueError as exc:
            self.skipTest(str(exc))
        req = [
            ("initialize", {}),
            ("tools/list", {}),
            ("tools/call", dict(name="inspect_recording")),
            ("tools/call", dict(name="export_video", arguments=dict(fps=60, duration_seconds=2))),
            ("tools/call", dict(name="replay")),
        ]
        run = subprocess.run(
            [sys.executable, "-m", "sharedpointer.recording", "--file", str(self.path)],
            input="".join(
                json.dumps(dict(jsonrpc="2.0", id=i, method=k, params=v)) + "\n"
                for i, (k, v) in enumerate(req)
            ),
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        replies = list(map(json.loads, run.stdout.splitlines()))
        self.assertFalse(replies[2]["result"]["structuredContent"]["replay_enabled"])
        result = replies[3]["result"]["structuredContent"]
        self.assertTrue(result.get("verified"), result)
        self.assertEqual((result["actors"], result["gestures"], result["frames"]), (3, 9, 120))
        self.assertTrue(Path(result["path"]).is_file())
        self.assertEqual(replies[4]["error"]["code"], -32602)
