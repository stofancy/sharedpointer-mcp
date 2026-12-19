"""Ordered foreground gestures. Window samples are a separate, explicit opt-in."""

import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

from sharedpointer.broker import RegionPolicy
from sharedpointer.channel import validate_roles
from sharedpointer.guards import require


def pixel_signature(im, points):
    digest = hashlib.sha256()
    for x, y in points:
        digest.update(im.crop((x - 32, y - 32, x + 33, y + 33)).convert("RGB").tobytes())
    return digest.hexdigest()


def label(t):
    return dict(
        width=t["width"],
        height=t["height"],
        dpi=t["dpi"],
        title_hash=hashlib.sha256(t["title"].encode("utf8")).hexdigest(),
    )


def samples(path):
    return Path(str(path) + ".frames")


class Recorder(RegionPolicy):
    def __init__(self, path, regions, t, duration, logger, *, video=False):
        super().__init__(regions, (t["width"], t["height"]))
        self.path = Path(path)
        self.logger = logger
        self.video = video
        self.before = self.after = None
        if video:
            require(not samples(path).exists(), "choose a new window sample directory")
        self.log = self.path.open("x", encoding="utf8", buffering=1)
        if video:
            try:
                samples(path).mkdir()
            except OSError:
                self.log.close()
                raise
        self.append(
            dict(
                event="open",
                protocol="shared-pointer/regions/1",
                target=label(t),
                regions=regions,
                hold_ms=duration,
                video=video,
            )
        )
        self.sent = set()
        self.receipts = set()

    def append(self, item):
        print(json.dumps(item, separators=(",", ":")), file=self.log)

    def plan(self, old, cur, role, method, args):
        start, end, detail = super().plan(old, cur, role, method, args)
        detail["signature"] = pixel_signature(cur.im, [start, end])
        if self.video:
            self.before = cur.im
        return start, end, detail

    def verify(self, pending, frame, elapsed):
        if self.video:
            self.after = frame.im
        return super().verify(pending, frame, elapsed)

    def sample(self, image):
        if image is None:
            return {}
        file = samples(self.path) / f"{len(self.sent):06d}.jpg"
        with file.open("xb") as stream:
            image.save(stream, format="JPEG", quality=94, subsampling=0)
        return {"sample_sha256": hashlib.sha256(file.read_bytes()).hexdigest()}

    def record(self, e):
        self.logger(e)
        if e["event"] == "sent":
            self.append(
                {
                    k: e[k]
                    for k in (
                        "event",
                        "role",
                        "method",
                        "request",
                        "start",
                        "end",
                        "signature",
                        "began_s",
                        "sent_s",
                    )
                }
                | self.sample(self.before)
            )
            self.before = self.after = None
            self.sent.add(e["request"])
        elif e["event"] == "reply" and e["request"] in self.sent and e["status"] == "sent":
            self.receipts.add(e["request"])
            self.append(dict(event="receipt", request=e["request"]))

    def finish(self, clean):
        complete = clean and self.sent == self.receipts and bool(self.sent)
        try:
            end = self.sample(self.after)
            self.append(dict(event="close", complete=complete, count=len(self.sent), **end))
        finally:
            self.log.close()


def load(path, t=None, *, allow_incomplete=False):
    path = Path(path)
    require(path.stat().st_size < 10_000_000, "recording too large")
    rows = [json.loads(x) for x in path.read_text(encoding="utf8").splitlines()]
    require(
        len(rows) > 2
        and rows[0]["event"] == "open"
        and rows[0]["protocol"] == "shared-pointer/regions/1",
        "not a region recording",
    )
    h = rows[0]
    if t is not None:
        require(h["target"] == label(t), "check target title, client dimensions and DPI")
    target = h["target"]
    w, height = target["width"], target["height"]
    require(
        type(w) is type(height) is int
        and 100 <= w <= 8192
        and 100 <= height <= 8192
        and w * height <= 33554432
        and type(target["dpi"]) is int
        and target["dpi"] > 0,
        "invalid recording geometry",
    )
    ms = h["hold_ms"]
    require(type(ms) is int and 0 <= ms <= 250, "invalid gesture duration")
    validate_roles(h["regions"])
    policy = RegionPolicy(h["regions"], (w, height))
    seen = set()
    receipts = set()
    commands = []
    for e in rows[1:-1]:
        key = e["request"]
        if e["event"] == "receipt":
            require(key in seen and key not in receipts, "receipt mismatch")
            receipts.add(key)
            continue
        require(
            e["event"] == "sent" and key not in seen and e["method"] in ("click", "drag"),
            "unknown or duplicate operation",
        )
        seen.add(key)
        left_edge, top, r, b = policy.bounds(e["role"])
        for point in [e["start"], e["end"]]:
            x, y = point
            require(
                type(x) is int and type(y) is int and left_edge <= x <= r and top <= y <= b,
                "outside area",
            )
        require(e["method"] == "drag" or e["start"] == e["end"], "invalid click")
        require(re.fullmatch("[a-f0-9]{64}", e["signature"]), "no screen precondition")
        commands.append(e)
    end = rows[-1]
    require(
        end.get("event") == "close" and end.get("count") == len(seen) and commands,
        "missing recording footer or gestures",
    )
    end["missing_receipts"] = len(seen - receipts)
    end["complete"] = end.get("complete") is True and not end["missing_receipts"]
    require(end["complete"] or allow_incomplete, "incomplete recording")
    return h, commands, end


def inspect(path, t):
    h, commands, _ = load(path, t)
    return commands, h["hold_ms"]


def play(path, t, *, live=False):
    commands, ms = inspect(path, t)
    # Inspecting a tape and producing an MP4 require no Windows input or capture modules.
    from sharedpointer.live import rendering, send_gesture
    from sharedpointer.winio import Capture, Lease, Writer, cursor, guard, now, unlocked_mouse

    with Lease() as lease, Capture(t) as cap, rendering(t, live) as pointers:
        w = Writer(t, lease)
        origin = cursor()
        for i, e in enumerate(commands):
            until = now() + 2
            while True:
                guard(t)
                if pointers:
                    pointers.check()
                require(
                    unlocked_mouse() and math.dist(cursor(), lease.last or origin) < 12,
                    "user input, stopped",
                )
                signature = pixel_signature(cap.grab(), [e["start"], e["end"]])
                if signature == e["signature"]:
                    break
                require(now() < until, "local screen differs, stopped before gesture " + str(i + 1))
                time.sleep(0.025)
            send_gesture(
                w, pointers, e["role"], e["request"], tuple(e["start"]), tuple(e["end"]), ms
            )
            print(i + 1, e["role"], e["method"], "sent", file=sys.stderr, flush=True)
    return len(commands)
