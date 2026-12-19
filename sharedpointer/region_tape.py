"""Optional recording for generic foreground click/drag. No images or arbitrary code in the trace."""

import hashlib
import json
import math
import time
from pathlib import Path

from sharedpointer.broker import RegionPolicy
from sharedpointer.channel import validate_roles
from sharedpointer.guards import require
from sharedpointer.winio import Capture, Gesture, Lease, Writer, cursor, guard, now, unlocked_mouse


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


class Recorder(RegionPolicy):
    def __init__(self, path, regions, t, duration, logger):
        super().__init__(regions, (t["width"], t["height"]))
        self.path = Path(path)
        self.logger = logger
        self.log = self.path.open("x", encoding="utf8", buffering=1)
        self.append(
            dict(
                event="open",
                protocol="shared-pointer/regions/1",
                target=label(t),
                regions=regions,
                hold_ms=duration,
            )
        )
        self.sent = set()
        self.receipts = set()

    def append(self, item):
        print(json.dumps(item, separators=(",", ":")), file=self.log)

    def plan(self, old, cur, role, method, args):
        start, end, detail = super().plan(old, cur, role, method, args)
        detail["signature"] = pixel_signature(cur.im, [start, end])
        return start, end, detail

    def record(self, e):
        self.logger(e)
        if e["event"] == "sent":
            self.sent.add(e["request"])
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
            )
        elif e["event"] == "reply" and e["request"] in self.sent and e["status"] == "sent":
            self.receipts.add(e["request"])
            self.append(dict(event="receipt", request=e["request"]))

    def finish(self, clean):
        self.append(
            dict(event="close", complete=clean and self.sent == self.receipts, count=len(self.sent))
        )
        self.log.close()


def inspect(path, t):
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
    require(h["target"] == label(t), "check target title, client dimensions and DPI")
    ms = h["hold_ms"]
    require(type(ms) is int and 0 <= ms <= 250, "invalid gesture duration")
    validate_roles(h["regions"])
    policy = RegionPolicy(h["regions"], (t["width"], t["height"]))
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
        left_edge, top, r, b = policy.rects[e["role"]]
        for point in [e["start"], e["end"]]:
            x, y = point
            require(
                type(x) is int
                and type(y) is int
                and left_edge + 4 <= x <= r - 4
                and top + 4 <= y <= b - 4,
                "outside area",
            )
        require(e["method"] == "drag" or e["start"] == e["end"], "invalid click")
        require(len(e["signature"]) == 64, "no screen precondition")
        commands.append(e)
    require(
        rows[-1] == dict(event="close", complete=True, count=len(seen))
        and seen == receipts
        and len(commands) > 0,
        "incomplete recording",
    )
    return commands, ms


def play(path, t):
    commands, ms = inspect(path, t)
    with Lease() as lease, Capture(t) as cap:
        w = Writer(t, lease)
        origin = cursor()
        for i, e in enumerate(commands):
            until = now() + 2
            while True:
                guard(t)
                require(
                    unlocked_mouse() and math.dist(cursor(), lease.last or origin) < 12,
                    "user input, stopped",
                )
                signature = pixel_signature(cap.grab(), [e["start"], e["end"]])
                if signature == e["signature"]:
                    break
                require(now() < until, "local screen differs, stopped before gesture " + str(i + 1))
                time.sleep(0.025)
            w.mouse(
                Gesture(tuple(e["start"]), tuple(e["end"])), 0 if e["method"] == "click" else ms
            )
            print(i + 1, e["role"], e["method"], "sent", flush=True)
