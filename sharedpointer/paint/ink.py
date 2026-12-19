"""Mouse strokes in Paint. Coordinates are relative to the visible unscaled paper."""

import math
import time
from pathlib import Path

from PIL import Image

from sharedpointer import foreground as ft
from sharedpointer.guards import require
from sharedpointer.paint import layout
from sharedpointer.winio import (
    DOWN,
    UP,
    Capture,
    Writer,
    cursor,
    emit_mouse,
    guard,
    mouse_event,
    now,
    unlocked_mouse,
)

PICK = {
    "ink": (1582, 122),
    "mid": (1630, 122),
    "light": (1630, 170),
    "paper": (1582, 170),
    "blue": (1918, 122),
    "red": (1726, 122),
}
RGB = {
    "ink": (0, 0, 0),
    "mid": (127, 127, 127),
    "light": (195, 195, 195),
    "paper": (255, 255, 255),
    "blue": (0, 162, 232),
    "red": (237, 28, 36),
}
PENCIL = (523, 130)
SAVE = (366, 38)


class Pen:
    paper_box = (430, 394, 2990, 1834)
    parking = (262, 946)
    pick = PICK
    colors = RGB

    def __init__(self, d, lease):
        self.d = d
        self.t = t = d["target"].copy()
        self.lease = lease
        self.writer = Writer(t, lease)
        self.start = cursor()
        self.lxy = self.start
        self.last = 0
        self.n = 0
        self.col = None
        self.size = (self.paper_box[2] - self.paper_box[0], self.paper_box[3] - self.paper_box[1])
        self.layout = d.get("layout")
        if self.layout:
            m = self.layout
            self.box = tuple(m["box"])
            self.pick = {name: tuple(pt) for name, pt in m["pick"].items()}
            self.parking = tuple(m["park"])
            self.pencil, self.edge, self.well, self.save_at = (
                tuple(m[k]) for k in ("pencil", "pencil_edge", "well", "save")
            )
        else:
            self.box = self.paper_box
            self.pencil, self.edge, self.well, self.save_at = PENCIL, (491, 130), (1510, 132), SAVE
        self.scaled = bool(self.layout and self.layout["ratio"] != 1)
        self.dirty = False
        self.check()

    def point(self, x, y):
        if self.scaled:
            return layout.point(self.layout, x, y)
        return self.box[0] + x, self.box[1] + y

    def points(self, paths):
        return [[self.point(*pt) for pt in p] for p in paths]

    def paper(self, frame):
        if not self.scaled:
            return frame.crop(self.box)
        with Image.open(self.d["file"]) as f:
            paper = f.convert("RGB")
        require(paper.size == self.size, "wrong saved canvas size")
        layout.proof(frame, self.box, paper)
        return paper

    def check(self):
        if getattr(self, "live", None):
            self.live.check()
        a = ft.current()
        if self.t["title"] != a["title"]:
            require(
                a["title"].lstrip("* ") == self.d["target"]["title"].lstrip("* "),
                "unexpected title",
            )
            self.t["title"] = a["title"]
        guard(self.t)
        want = self.layout or dict(client=(3420, 2005), dpi=192)
        require(
            (self.t["width"], self.t["height"]) == tuple(want["client"])
            and self.t["dpi"] == want["dpi"],
            "uncalibrated Paint layout",
        )
        if not unlocked_mouse() and now() - self.last < 0.015:
            time.sleep(0.01)
        require(unlocked_mouse(), "user button held")
        if math.dist(cursor(), self.lxy) >= 12:
            until = min(self.last + 0.08, now() + 0.04)
            while now() < until and math.dist(cursor(), self.lxy) >= 12:
                time.sleep(0.002)
            require(math.dist(cursor(), self.lxy) < 12, "user cursor moved")

    def shot(self):
        self.check()
        with Capture(self.t) as cap:
            for _ in range(10):
                try:
                    return cap.grab()
                except RuntimeError as e:
                    if str(e) != "target obscured":
                        raise
                    time.sleep(0.08)
                    self.check()
            return cap.grab()

    def park(self):
        # Leaving the mouse on a palette swatch can open a Paint tooltip.
        xy = self.parking
        self.check()
        require(ft.same(self.t, *xy), "parking point obstructed")
        emit_mouse(self.writer.absolute(xy))
        self.last = now()
        self.lxy = self.lease.last = (self.t["x"] + xy[0], self.t["y"] + xy[1])
        time.sleep(0.045)

    def send(self, items):
        self.check()
        events = []
        for path in items:
            p = path[0]
            for xy in (p, path[-1], path[len(path) // 2]):
                require(ft.same(self.t, *xy), "path obstructed")
            events += [self.writer.absolute(p), mouse_event(0, 0, DOWN)]
            events.extend(self.writer.absolute(pt) for pt in path[1:])
            events.append(mouse_event(0, 0, UP))
        begin = now()
        emit_mouse(*events)
        self.last = now()
        last = items[-1][-1]
        self.lxy = self.lease.last = (self.t["x"] + last[0], self.t["y"] + last[1])
        return begin, self.last

    def tap(self, p, delay=0.045):
        r = self.send([[p]])
        if delay:
            time.sleep(delay)
        return r

    def colour(self, c, delay=0.035):
        if self.col != c:
            self.tap(self.pick[c], delay)
            self.col = c

    def prepare(self):
        im = self.shot()
        x, y, a, b = self.box
        require(
            all(
                im.getpixel(q) == (255, 255, 255)
                for q in [(x, y), (a - 1, b - 1), (x, b - 1), (a - 1, y)]
            ),
            "paper not at 100%",
        )
        require(layout.extent(im) == self.box, "paper not in expected position")
        require(
            {c: im.getpixel(p) for c, p in self.pick.items()} == self.colors,
            "Paint palette changed",
        )
        require(im.getpixel(self.pencil) == (238, 206, 130), "pencil not in expected position")
        require(im.crop(self.box).getextrema() == ((255, 255),) * 3, "document must be blank")
        self.tap(self.pencil, 0.14)
        self.colour("ink", 0.1)
        self.park()
        im = self.shot()
        require(im.getpixel(self.well) == RGB["ink"], "black ink not selected")
        require(layout.ready(im, self.edge), "pencil selection not confirmed")
        ready = self.shot()
        require(
            ready.getpixel(self.well) == RGB["ink"] and layout.ready(ready, self.edge),
            "tool selection not stable",
        )

    def draw(self, paths):
        x, y, _, _ = self.box
        items = []
        for pts in paths:
            require(len(pts) > 0, "empty stroke")
            require(
                all(0 <= a < self.size[0] and 0 <= b < self.size[1] for a, b in pts),
                "outside paper",
            )
            items.append([self.point(a, b) for a, b in pts])
        if self.n == 0:
            # The first mouse-down can initialize Paint's input path. Repeat positions
            # at the start of that one trace without adding a stroke or a new point.
            first = items[0]
            items[0] = [pt for pt in first[:80] for _ in range(2)] + first[80:]
        result = self.send(items)
        self.dirty = True
        self.n += len(paths)
        return result

    def save(self):
        name = Path(self.d["file"])
        if self.scaled and not self.dirty:
            return name
        before = name.stat().st_mtime_ns
        time.sleep(0.23)
        self.tap(self.save_at, 0.13)
        self.park()
        end = now() + 8
        while now() < end:
            if name.stat().st_mtime_ns != before:
                try:
                    with Image.open(name) as im:
                        require(im.size == self.size, "unexpected document size")
                        im.load()
                    time.sleep(0.2)
                    self.check()
                    self.dirty = False
                    return name
                except OSError:
                    pass
            time.sleep(0.1)
        raise RuntimeError("Paint did not save in time")
