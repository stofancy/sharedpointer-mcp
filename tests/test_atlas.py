"""Validate real stdio receipts and the pure planner. No desktop access."""

import unittest

from benchmarks.workload import submissions
from sharedpointer.paint import geometry
from sharedpointer.paint.atlas import scheduler, spec
from sharedpointer.paint.atlas.gateway import digest


class AtlasTests(unittest.TestCase):
    def test_short_stdio(self):
        actors = submissions()
        plan = scheduler.plan(actors)
        stats = scheduler.summary(actors, plan)
        self.assertEqual((stats["count"], stats["strokes"], stats["vertices"]), (12, 35, 257))
        self.assertEqual([s for _, s, *_ in plan], sorted(s for _, s, *_ in plan))
        for name, user in actors.items():
            for stage, layer in enumerate(user["layers"], 1):
                paths = [
                    [ink, points]
                    for role, phase, _, ink, batch in plan
                    if role == name and phase == stage
                    for points in batch
                ]
                self.assertEqual(layer, paths)

    def test_palette_is_per_adapter(self):
        self.assertIn("steel", spec.Sheet.palette)
        self.assertNotIn("steel", geometry.Sheet.palette)
        with self.assertRaises(ValueError):
            geometry.validate("plan", [["steel", [[100, 240]]]])

    def test_legend_cannot_cross_other_panels(self):
        with self.assertRaisesRegex(ValueError, "legend enters"):
            spec.validate("legends", [["blue", [[0, 250], [1490, 250]]]])

    def test_both_receipts_checked(self):
        msg = dict(
            request="trial", agent_id="mast", time_ns=50, endpoint_pid=2, endpoint_parent_pid=1
        )
        side = dict(
            receipt=msg,
            tool="observe",
            agent_id="mast",
            endpoint_pid=2,
            began_ns=40,
            finished_ns=80,
            arguments_hash=digest({}),
        )
        client = dict(side, launcher_pid=1)

        def check(left, right):
            scheduler.verify_transport(msg, "observe", {}, left, right)

        check([client], [side])
        check([], [side])
        check([side], [])
        for left, right in [
            ([], []),
            ([client], [dict(side, endpoint_pid=3)]),
            ([dict(client, launcher_pid=66)], [side]),
            ([client], [dict(side, arguments_hash="bad")]),
            ([client, client], [side]),
            ([client], [dict(side, finished_ns=49)]),
        ]:
            with self.assertRaises(RuntimeError):
                check(left, right)
