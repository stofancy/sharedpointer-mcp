"""Offline export regressions. No attachment to a desktop or injection of inputs."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sharedpointer.paint import media_export as media
from sharedpointer.paint import video_mcp as server


class ExportTests(unittest.TestCase):
    def test_paint_titles_are_owned_by_the_example(self):
        from sharedpointer.paint.captions import STYLES, appearance

        colors = set()
        for agent in list(STYLES)[:12]:
            name, tint, _ = appearance(agent, colors)
            self.assertNotEqual(name, agent)
            self.assertNotIn(tint, colors)
            colors.add(tint)

    def test_mcp_video_transport(self):
        requests = [
            dict(jsonrpc="2.0", id=1, method="initialize", params={}),
            dict(jsonrpc="2.0", method="notifications/initialized"),
            dict(jsonrpc="2.0", id=2, method="tools/list", params={}),
            dict(jsonrpc="2.0", id=3, method="tools/call", params={"name": "list_recordings"}),
            dict(
                jsonrpc="2.0",
                id=4,
                method="tools/call",
                params={"name": "export_video", "arguments": {"job": "../x"}},
            ),
        ]
        run = subprocess.run(
            [sys.executable, "-m", "sharedpointer.paint.video_mcp"],
            capture_output=True,
            check=True,
            text=True,
            input="\n".join(map(json.dumps, requests)) + "\n",
            timeout=20,
        )
        replies = [json.loads(line) for line in run.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2, 3, 4])
        self.assertEqual(
            [t["name"] for t in replies[1]["result"]["tools"]], ["list_recordings", "export_video"]
        )
        self.assertIn("recordings", replies[2]["result"]["structuredContent"])
        self.assertTrue(replies[-1]["result"]["isError"])

    def test_bounds(self):
        with patch.object(media, "ffmpeg", side_effect=AssertionError("must not render")):
            for args in [
                {"mode": "movie"},
                {"fps": 59},
                {"fps": True},
                {"output": "x.mp4"},
                {"duration_seconds": 181},
                {"duration_seconds": 1},
                {"duration_seconds": 10.0},
            ]:
                with self.assertRaises(ValueError):
                    media.export(Path("Invalid"), args)
            for args in [
                {},
                {"job": ".."},
                {"job": "C:/tmp"},
                {"job": "/x"},
                {"job": "ok", "layout": "bad"},
            ]:
                with self.assertRaises(ValueError):
                    server.call("export_video", args)

    def test_reject_incomplete_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "BadJob"
            with self.assertRaisesRegex(ValueError, "Complete and save"):
                media.export(base, {})
            with self.assertRaisesRegex(ValueError, "outside"):
                media.local(base, "../foo")
            with self.assertRaisesRegex(ValueError, "No live window samples"):
                media.captures(base, [base], None, (30, 15))

    def test_verified_projection(self):
        from sharedpointer.paint import layout

        view = dict(origin=(857.466, 663.806), ratio=1.3995, box=(858, 664, 5156, 2813))
        # The right and bottom border can show a resize handle at fractional zoom.
        for xy in [(3071, 0), (0, 1535)]:
            with self.assertRaisesRegex(RuntimeError, "resize border"):
                layout.point(view, *xy)
        for axis, limit, start, stop in [(0, 3071, 858, 5156), (1, 1535, 664, 2813)]:
            coords = [
                layout.point(view, n if axis == 0 else 0, n if axis == 1 else 0)[axis]
                for n in range(limit)
            ]
            self.assertTrue(all(a < b for a, b in zip(coords, coords[1:])))
            self.assertTrue(start <= coords[0] <= coords[-1] < stop)
        self.assertEqual(layout.point(dict(origin=(174, 346), ratio=1), 0, 0), (174, 346))

    def test_window_comparison(self):
        from sharedpointer.paint import layout

        paper = media.Image.new("RGB", (128, 64), "white")
        view = media.Image.new("RGB", (256, 128), "white")
        self.assertEqual(layout.proof(view, (0, 0, 256, 128), paper), 0)
        view.paste("black", (0, 0, 250, 100))
        with self.assertRaisesRegex(RuntimeError, "zoomed display"):
            layout.proof(view, (0, 0, 256, 128), paper)


if __name__ == "__main__":
    unittest.main()
