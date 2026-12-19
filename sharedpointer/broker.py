"""One writer, independent clients. No dependency on a specific application."""

from __future__ import annotations

import math
import secrets
import time
from collections import deque
from dataclasses import dataclass

from PIL import ImageChops

from sharedpointer import channel


class Reject(ValueError):
    pass


def point(pair, size):
    if (
        not isinstance(pair, (list, tuple))
        or len(pair) != 2
        or not all(type(v) in (float, int) and 0 <= v <= 1 for v in pair)
    ):
        raise Reject("expected a normalized [x,y] pair")
    return tuple(round(v * (size[i] - 1)) for i, v in enumerate(pair))


@dataclass
class Frame:
    ts: float
    im: object
    mode: str = "foreground"
    _jpeg: str | None = None

    def encoded(self):
        if self._jpeg is None:
            self._jpeg = channel.jpeg(self.im)
        return self._jpeg


@dataclass
class Request:
    role: str
    key: str
    method: str
    args: dict
    stamp: float
    deadline: float


@dataclass
class Pending:
    request: Request
    before: Frame
    start: tuple
    end: tuple
    began: float
    sent: float
    detail: dict


class RegionPolicy:
    """Disjoint normalized rectangles, given explicitly by the operator."""

    def __init__(self, regions, size):
        if not 1 <= len(regions) <= 12:
            raise ValueError("use 1 to 12 distinct clients")
        self.rects = {}
        for role, coords in regions.items():
            if len(coords) != 4:
                raise ValueError("each region needs 4 coordinates")
            x, y = point(coords[:2], size)
            a, b = point(coords[2:], size)
            if a - x < 12 or b - y < 12:
                raise ValueError("region too small")
            for left_edge, t, r, d in self.rects.values():
                if min(a, r) >= max(x, left_edge) and min(b, d) >= max(y, t):
                    raise ValueError("regions must not overlap")
            self.rects[role] = (x, y, a, b)

    def hint(self, frame, role):
        return dict(allowed_pixels=self.rects[role])

    def plan(self, old, cur, role, method, args):
        if method == "click" and set(args) == {"at", "token"}:
            start = end = point(args["at"], cur.im.size)
        elif method == "drag" and set(args) == {"start", "end", "token"}:
            start, end = (point(args[k], cur.im.size) for k in ("start", "end"))
        else:
            raise Reject("invalid action")
        x, y, a, b = self.rects[role]
        for px, py in (start, end):
            if not (x + 4 <= px <= a - 4 and y + 4 <= py <= b - 4):
                raise Reject("outside assigned area")
            patch = (px - 32, py - 32, px + 33, py + 33)
            diff = ImageChops.difference(old.im.crop(patch), cur.im.crop(patch)).convert("L")
            if sum(diff.histogram()[20:]) > 60:
                raise Reject("source or destination changed")
        return start, end, {}

    def verify(self, pending, frame, elapsed):
        if elapsed < 0.095:
            return None
        rect = self.rects[pending.request.role]
        diff = ImageChops.difference(pending.before.im.crop(rect), frame.im.crop(rect)).convert("L")
        return "sent", dict(
            region_pixels_changed=sum(diff.histogram()[20:]), check="verify visually"
        )


class Broker:
    """Each frame: finish previous receipts, admit requests, then one turn per ready role."""

    def __init__(
        self,
        root,
        roles,
        policy,
        perform,
        record,
        ttl=18.0,
        queue_limit=1.0,
        clock=time.perf_counter,
        fresh_after_input=False,
        identified_input=False,
    ):
        self.root, self.roles, self.policy = root, tuple(roles), policy
        self.perform, self.record, self.clock = perform, record, clock
        self.ttl, self.queue_limit = ttl, queue_limit
        self.fresh_after_input = fresh_after_input
        self.identified_input = identified_input
        self.ready = deque()
        self.busy = set()
        self.latest = {}
        self.pending = {}
        self.finished = 0
        self.start = clock()
        channel.create(root, self.roles)

    def log(self, event, **values):
        self.record(dict(event=event, t=round(self.clock() - self.start, 6), **values))

    def valid(self, r):
        t = self.clock()
        if t > r.deadline or t - r.stamp > self.queue_limit or r.stamp > t + 0.01:
            raise Reject("expired in queue")
        if (self.root / r.role / (r.key + ".cancel")).exists():
            raise Reject("cancelled before input")

    def reply(self, r, status, frame=None, **detail):
        data = dict(role=r.role, request=r.key, status=status, **detail)
        if frame is not None:
            token = secrets.token_hex(6)
            self.latest[r.role] = (token, frame)
            data.update(
                token=token,
                phase=frame.mode,
                observed_s=round(frame.ts - self.start, 5),
                image_size=frame.im.size,
                valid_s=self.ttl,
                **self.policy.hint(frame, r.role),
            )
        self.log("reply", **data)
        if frame is not None:
            data["jpeg"] = frame.encoded()
        channel.atomic(self.root / r.role / (r.key + ".reply"), data)
        self.busy.discard(r.role)

    def receive(self):
        arrivals = []
        for role in self.roles:
            for key, raw in channel.requests(self.root / role):
                try:
                    r = Request(
                        role, key, raw["method"], raw["args"], raw["stamp"], raw["deadline"]
                    )
                    if (
                        type(r.stamp) not in (float, int)
                        or type(r.deadline) not in (float, int)
                        or not (
                            math.isfinite(r.stamp)
                            and math.isfinite(r.deadline)
                            and isinstance(r.args, dict)
                            and r.method in ("observe", "drag", "click")
                        )
                    ):
                        raise ValueError()
                except (TypeError, KeyError, ValueError):
                    channel.atomic(
                        self.root / role / (key + ".reply"),
                        dict(status="rejected", reason="malformed"),
                    )
                    continue
                arrivals.append(r)
        for r in sorted(arrivals, key=lambda a: a.stamp):
            self.log(
                "received",
                role=r.role,
                request=r.key,
                method=r.method,
                args=r.args,
                submitted_s=round(r.stamp - self.start, 6),
            )
            if r.role in self.busy:
                channel.atomic(
                    self.root / r.role / (r.key + ".reply"),
                    dict(status="rejected", reason="one outstanding request per role"),
                )
                self.log("busy", role=r.role, request=r.key)
            else:
                self.busy.add(r.role)
                self.ready.append(r)

    def dispatch(self, r, frame):
        self.valid(r)
        if r.method == "observe":
            self.reply(r, "observed", frame)
            return
        token, old = self.latest.get(r.role, (None, None))
        if not token or r.args.get("token") != token:
            raise Reject("fresh observation required")
        del self.latest[r.role]  # single use, including failed attempts
        age = self.clock() - old.ts
        if age > self.ttl:
            raise Reject("stale observation")
        if frame.ts < old.ts:
            raise Reject("out-of-order screen")
        start, end, info = self.policy.plan(old, frame, r.role, r.method, r.args)
        self.valid(r)
        if self.clock() - frame.ts > 0.18:
            raise Reject("input frame too old")
        began, sent = (
            self.perform(start, end, r.role, r.key)
            if self.identified_input
            else self.perform(start, end)
        )
        p = Pending(r, frame, start, end, began, sent, info)
        self.pending[r.role] = p
        self.log(
            "sent",
            request=r.key,
            role=r.role,
            method=r.method,
            start=start,
            end=end,
            began_s=round(began - self.start, 6),
            sent_s=round(sent - self.start, 6),
            pre_s=round(frame.ts - self.start, 6),
            source_s=round(old.ts - self.start, 6),
            phase=frame.mode,
            observed_phase=old.mode,
            age_ms=round(age * 1000, 2),
            queue_ms=round((began - r.stamp) * 1000, 3),
            **info,
        )

    def complete(self, frame):
        for role, p in list(self.pending.items()):
            elapsed = frame.ts - p.sent
            if elapsed <= 0:
                continue
            result = self.policy.verify(p, frame, elapsed)
            if result is None and elapsed < 0.48:
                continue
            status, proof = result or ("unknown", dict(reason="no reliable visual evidence"))
            del self.pending[role]
            self.finished += 1
            self.reply(
                p.request,
                status,
                frame,
                actual_start=p.start,
                destination=p.end,
                input_ms=round(1000 * (p.sent - p.began), 3),
                visible_ms=round(1000 * elapsed, 2),
                **proof,
            )

    def tick(self, frame):
        self.complete(frame)
        self.receive()
        while self.ready:
            if self.clock() - frame.ts > 0.14:
                try:
                    self.valid(self.ready[0])
                except Reject as e:
                    self.reply(self.ready.popleft(), "rejected", reason=str(e))
                    continue
                break
            r = self.ready.popleft()
            try:
                self.dispatch(r, frame)
            except Reject as e:
                self.reply(r, "rejected", frame, reason=str(e))
            if self.fresh_after_input and r.role in self.pending:
                break

    def close(self):
        for p in self.pending.values():
            self.reply(p.request, "unknown", reason="session ended before verification")
        for r in self.ready:
            self.reply(r, "rejected", reason="session ended before dispatch")
        channel.atomic(self.root / "closed", {})
