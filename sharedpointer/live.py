"""Live role pointers for the one-writer MCP hosts. Inputs flow in one direction:
accepted mouse events -> small, transparent windows. No clocked replay or saved tape."""

from __future__ import annotations

import json
import math
import queue
import threading
from bisect import bisect_right
from contextlib import nullcontext

from PIL import ImageChops

from sharedpointer import foreground as ft
from sharedpointer.channel import ROLE, atomic
from sharedpointer.cursors import sprite, style
from sharedpointer.guards import require
from sharedpointer.pointer_window import Window, flush, messages
from sharedpointer.winio import Capture, Gesture, Ptr, _live_capture, foreground, guard, now, u


def send_gesture(writer, pointers, role, request, start, end, hold_ms):
    """Live control and replay share the same writer and accepted-event notification."""

    def notify(path, kind):
        pointers.sent(role, request, [path], kind=kind)

    return writer.mouse(
        Gesture(start, end), 0 if start == end else hold_ms, notify if pointers else None
    )


def rendering(target, enabled, **options):
    return Live(target, **options) if enabled else nullcontext(None)


def matches(t):
    """Worker-side stop even if the sender is waiting for another agent."""
    if foreground() != t["hwnd"] or u.GetAsyncKeyState(27) & 0x8000:
        return False
    try:
        other = ft.current()
    except (ValueError, RuntimeError):
        return False
    return all(other[k] == t[k] for k in ("pid", "hwnd", "x", "y", "width", "height", "dpi")) and (
        other["title"].lstrip("* ") == t["title"].lstrip("* ")
    )


def clean_source(t, paint):
    # On some compositors a client DC is black. Compare to a verified, unobscured
    # desktop BEFORE using it. Dynamic/non-Paint windows keep screen-based reads.
    if paint:
        with Capture(t) as cap:
            frame = cap.grab("display")
            for source in ("client", "paint"):
                try:
                    other = cap.grab(source)
                except RuntimeError:
                    continue
                if ImageChops.difference(frame, other).getbbox() is None:
                    return source
    return "exclude"


class Motion:
    """Interpolate only acknowledged coordinates. Never invent future actions.
    A fresher packet replaces unfinished visual motion. Lag never accumulates."""

    def __init__(self, initial):
        self.a = [initial]
        self.ts = [0.0]
        self.until = self.start = -10.0

    def at(self, t):
        if t >= self.until:
            return self.a[-1]
        if t <= self.start:
            return self.a[0]
        d = (t - self.start) / (self.until - self.start) * self.ts[-1]
        i = min(len(self.a) - 2, bisect_right(self.ts, d) - 1)
        x, y = self.a[i]
        u, v = self.a[i + 1]
        p = (d - self.ts[i]) / (self.ts[i + 1] - self.ts[i])
        return round(x + (u - x) * p), round(y + (v - y) * p)

    def feed(self, t, points, instant=False):
        start = self.at(t)
        self.a = [start]
        self.ts = [0.0]
        for p in points:
            if self.a[-1] != p:
                # Keep long jumps between independent strokes from absorbing the
                # entire visual budget when a burst contains many tiny paths.
                self.ts.append(self.ts[-1] + min(180.0, math.dist(self.a[-1], p)))
                self.a.append(p)
        self.start = t
        self.until = t + (
            0 if instant or not self.ts[-1] else min(0.090, 0.018 + self.ts[-1] / 5200)
        )


class Actor:
    def __init__(self, t, name, tint, identity, initial, exclude):
        self.name, self.tint = name, tint
        self.identity = identity
        self.t = t
        self.motion = Motion(initial)
        self.seen = -10.0
        self.shapes = {}
        self.side = (
            identity in ("profile", "rear", "nozzle", "elevations"),
            identity in ("radome", "canopy", "inlet", "wheels", "fin", "nozzle", "details"),
        )
        self.rect = None
        self.win = Window(exclude)
        self.last = None

    def shape(self, side):
        if side not in self.shapes:
            self.shapes[side] = sprite(
                self.name, self.tint, self.t["dpi"], *side, limit=self.t["width"]
            )
        return self.shapes[side]

    def draw(self, t):
        x, y = self.motion.at(t)
        alpha = 255 if t - self.seen < 0.28 else 193
        if self.last == (x, y, alpha):
            return False
        self.last = (x, y, alpha)
        left_edge, top, w, h = (self.t[k] for k in ("x", "y", "width", "height"))
        side = self.side
        width, height, hx, hy, _ = self.shape(side)
        if x - hx + width > w + 3:
            side = (True, side[1])
        elif x - hx < -3:
            side = (False, side[1])
        if y - hy + height > h + 3:
            side = (side[0], True)
        elif y - hy < -3:
            side = (side[0], False)
        shape = self.shape(side)
        sw, sh, dx, dy, _ = shape
        self.rect = (x - dx, y - dy, x - dx + sw, y - dy + sh)
        self.win.put(
            shape, (x + left_edge, y + top), alpha, (left_edge, top, left_edge + w, top + h)
        )
        return True


class Live:
    """Exactly one window per stable agent ID, scoped to one foreground lease."""

    def __init__(self, target, *, paint=False, ready=None, root=None):
        self.target = target.copy()
        self.key = (target["hwnd"], target["pid"])
        self.paint = paint
        self.root = root
        self.initial = ready or {}
        self.wake = threading.Event()
        self.exit = threading.Event()
        self.online = threading.Event()
        self.inbox = queue.SimpleQueue()
        self.error = None
        self.stats = {}
        self.thread = threading.Thread(target=self.run, daemon=True, name="SharedPointer.Live")

    def __enter__(self):
        guard(self.target)
        require(self.key not in _live_capture, "duplicate live pointer layer")
        self.source = clean_source(self.target, self.paint)
        _live_capture[self.key] = "display" if self.source == "exclude" else self.source
        self.started = now()
        try:
            self.thread.start()
            require(self.online.wait(6), "live pointer startup timeout")
            self.check()
            guard(self.target)
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def check(self):
        if self.error:
            raise RuntimeError("live pointers: " + str(self.error)) from self.error
        require(self.thread.is_alive() and not self.exit.is_set(), "live pointer thread stopped")

    def sent(self, identity, request, paths, offset=(0, 0), kind="lines"):
        stamp = now()
        points = [(a + offset[0], b + offset[1]) for p in paths for a, b in p]
        require(points and ROLE.fullmatch(identity), "invalid cursor identity or points")
        require(
            all(
                0 <= x < self.target["width"] and 0 <= y < self.target["height"] for x, y in points
            ),
            "pointer outside client",
        )
        self.inbox.put((stamp, identity, request, points, kind, len(paths)))
        self.wake.set()

    def run(self):
        actors = {}
        colors = set()
        submitted = frames = changes = peak = 0
        latencies = []
        log = None

        def actor(key, xy):
            if key not in actors:
                require(
                    ROLE.fullmatch(key) and len(actors) < 64, "invalid or excessive pointer IDs"
                )
                name, tint = style(key, colors, paint=self.paint)
                actors[key] = Actor(self.target, name, tint, key, xy, self.source == "exclude")
                colors.add(tint)
            return actors[key]

        try:
            u.SetThreadDpiAwarenessContext(Ptr(-4))
            if self.root:
                log = (self.root / "cursors.jsonl").open("x", encoding="utf8", buffering=1)
            for key, pt in self.initial.items():
                actor(key, pt)
            while True:
                self.wake.clear()
                messages()
                if not matches(self.target):
                    if self.exit.is_set():
                        break
                    raise RuntimeError("foreground, document or layout changed, or Esc pressed")
                batch = []
                while not self.inbox.empty():
                    stamp, key, request, points, kind, n = self.inbox.get_nowait()
                    a = actor(key, points[0])
                    a.motion.feed(stamp, points, instant=kind == "move")
                    a.seen = stamp
                    submitted += 1
                    batch.append((stamp, key, request, kind, n, points[-1]))
                t = now()
                changed = sum(a.draw(t) for a in actors.values())
                if changed:
                    frames += 1
                changes += changed
                peak = max(peak, len(actors))
                displayed = now()
                for stamp, key, request, kind, n, point in batch:
                    latency = round((displayed - stamp) * 1000, 3)
                    latencies.append(latency)
                    if log:
                        row = dict(
                            t=round(stamp - self.started, 6),
                            agent_id=key,
                            request=request,
                            kind=kind,
                            count=n,
                            endpoint=point,
                            dispatch_ms=latency,
                            visible=len(actors),
                        )
                        print(json.dumps(row, separators=(",", ":")), file=log)
                if not self.online.is_set():
                    flush()
                    self.online.set()
                if self.exit.is_set() and self.inbox.empty():
                    break
                self.wake.wait(0.010 if any(a.motion.until > t for a in actors.values()) else 0.022)
        except Exception as e:
            self.error = e
        finally:
            for a in actors.values():
                a.win.close()
            messages()
            if log:
                log.close()
            timings = sorted(latencies) or [0]
            self.stats = dict(
                source=self.source,
                hwnd=self.key[0],
                pid=self.key[1],
                peak=peak,
                submissions=submitted,
                updates=changes,
                frames=frames,
                p95_dispatch_ms=timings[math.ceil(len(timings) * 0.95) - 1],
                max_dispatch_ms=timings[-1],
                agents={
                    k: dict(title=a.name, color=a.tint, last=a.motion.a[-1], bounds=a.rect)
                    for k, a in actors.items()
                },
                closed=all(not a.win.h for a in actors.values()),
                error=str(self.error) if self.error else None,
            )
            self.online.set()

    def __exit__(self, typ, value, tb):
        self.exit.set()
        self.wake.set()
        try:
            if self.thread.ident:
                self.thread.join(4)
            require(not self.thread.is_alive(), "pointer cleanup timed out")
            if self.root and self.stats:
                atomic(self.root / "cursors.json", self.stats)
        finally:
            _live_capture.pop(self.key, None)
        if self.error and typ is None:
            raise RuntimeError("live pointers: " + str(self.error)) from self.error
