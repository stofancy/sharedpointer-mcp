"""Bounded repair of confirmed gaps in originally requested straight strokes only."""

import time

from PIL import ImageChops

from sharedpointer.guards import require
from sharedpointer.paint.atlas.confirm import missing_runs
from sharedpointer.paint.atlas.spec import COLORS
from sharedpointer.paint.journal import rgbhash, unexpected_ink
from sharedpointer.winio import now


def flatten(ops):
    return [
        (role, stage, request, c, pts) for role, stage, request, c, paths in ops for pts in paths
    ]


def allowed(path, pt):
    x, y = pt
    a, b = path[0]
    for u, v in path:
        if (
            (x, y) == (u, v)
            or (a == u == x and min(b, v) <= y <= max(b, v))
            or (b == v == y and min(a, u) <= x <= max(a, u))
        ):
            return True
        a, b = u, v
    return False


def check_touch(e, logical):
    i = e["source_stroke"] - 1
    require(0 <= i < len(logical), "invalid gap origin")
    r, s, q, c, path = logical[i]
    require(
        (r, s, q, c) == (e["role"], e["stage"], e["request"], e["color"]), "not the original pen"
    )
    points = e["points"]
    require(
        1 <= len(points) <= 96 and all(allowed(path, pt) for pt in points),
        "unplanned corrective movement",
    )
    require(all(b == [a[0] + 1, a[1]] for a, b in zip(points, points[1:])), "non-contiguous line")


def send(pen, c, points):
    old = pen.col
    pen.colour(c, 0.04)
    path = [pen.point(u, v) for u, v in points]
    pen.send([[point for point in path for _ in range(3)]])
    pen.dirty = True
    pen.colour(old, 0.04)
    pen.park()


def check_result(paper, after, runs, logical):
    delta = ImageChops.difference(paper, after)
    for i, ps in runs:
        for xy in ps:
            require(
                after.getpixel(tuple(xy)) == COLORS[logical[i][3]],
                "missing requested colour after retry",
            )
            delta.putpixel(tuple(xy), (0, 0, 0))
    require(delta.getbbox() is None, "other pixels changed during correction")


def mend(rec, paper, logical, *, active=False):
    """Must have a stable, foreground, owned paper; no corrections spanning other inputs."""
    if active:
        require(
            unexpected_ink(rec.previous, paper, rec.pending) is None, "outside ink before retry"
        )
    runs = missing_runs(logical, paper, COLORS)
    if not runs:
        return False
    require(
        len(runs) <= 16 and sum(len(ps) for i, ps in runs) <= 96,
        "too many gaps, stop for inspection",
    )
    require(
        rgbhash(paper) == rgbhash(rec.p.paper(rec.p.shot())),
        "canvas not stable enough for a repair",
    )
    for i, points in runs:
        r, s, q, c, _ = logical[i]
        data = dict(
            source_stroke=i + 1,
            role=r,
            stage=s,
            request=q,
            color=c,
            points=points,
            restore=rec.p.col,
        )
        check_touch(data, logical)
        t = now()
        send(rec.p, c, points)
        rec.record("retouch", t, **data)
        if getattr(rec.p, "live", None):
            rec.p.live.sent(r, q, rec.p.points([points]), kind="retouch")
        print("Rechecked gap", i + 1, r, c, points[0], points[-1], flush=True)
    time.sleep(0.24)
    if rec.p.scaled:
        rec.p.save()
    after = rec.p.paper(rec.p.shot())
    check_result(paper, after, runs, logical)
    if active:
        rec.pending.extend(ps for _, ps in runs)
    else:
        rec.previous = after
    rec.screenshot(True)
    return True
