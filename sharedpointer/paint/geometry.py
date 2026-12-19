"""Small, application-independent stroke planner. It outputs mouse paths, never an image."""

import re
from math import ceil, cos, dist, floor, hypot, pi, sin

ZONES = {
    "plan": (66, 205, 1280, 840),
    "elevations": (1424, 205, 1080, 840),
    "details": (80, 1138, 2400, 210),
    "editor": (0, 0, 2560, 1440),
}
PALETTE = {"ink", "mid", "light", "paper", "blue", "red"}


def unique(pts):
    a = []
    for x, y in pts:
        pt = (round(x), round(y))
        if not a or pt != a[-1]:
            a.append(pt)
    return a


def expand(pts, w):
    # Use short connected passes in opposite directions. Keep the mouse button down.
    if w <= 1:
        return unique(pts)
    off = {2: [(0, 0), (1, 0), (1, 1), (0, 1)], 3: [(0, -1), (1, 0), (0, 0), (0, 1), (-1, 0)]}.get(
        w
    )
    if off is None:
        off = []
        for j in range(w):
            yy = j - (w - 1) / 2
            for i in range(w) if j % 2 == 0 else reversed(range(w)):
                if hypot(i - (w - 1) / 2, yy) <= w / 2 + 0.1:
                    off.append((i - (w - 1) // 2, j - (w - 1) // 2))
    return unique(
        (x + dx, y + dy)
        for i, (dx, dy) in enumerate(off)
        for x, y in (pts if not i % 2 else reversed(pts))
    )


def runs_to_paths(rows):
    # Join only overlapping line spans from adjacent rows, at a point inside both spans.
    # This is used for filled contours and glyphs. Each run remains an ordinary pencil trace.
    prev = []
    out = []
    for y, spans in rows:
        active = []
        for left_edge, r in spans:
            if left_edge > r:
                continue
            candidates = [
                (abs(a[-1][0] - left_edge) + abs(a[-1][0] - r), j)
                for j, (l0, r0, a) in enumerate(prev)
                if y == a[-1][1] + 1 and l0 <= r and left_edge <= r0
            ]
            if not candidates:
                a = [(left_edge, y), (r, y)]
                out.append(a)
            else:
                _, j = min(candidates)
                l0, r0, a = prev.pop(j)
                x = a[-1][0]
                bridge = max(left_edge, min(r, x))
                if bridge != x:
                    a.append((bridge, y - 1))
                a.append((bridge, y))
                if abs(bridge - left_edge) < abs(bridge - r):
                    a.extend([(left_edge, y), (r, y)])
                else:
                    a.extend([(r, y), (left_edge, y)])
            active.append((left_edge, r, a))
        prev = active
    return [unique(p) for p in out if p]


def interior(parts):
    rows = {}
    for pts in parts:
        for (x, y), (a, b) in zip(pts, pts[1:] + pts[:1]):
            if y == b:
                continue
            for j in range(ceil(min(y, b)), ceil(max(y, b))):
                rows.setdefault(j, []).append(x + (j - y) * (a - x) / (b - y))

    def spans():
        for y, xs in sorted(rows.items()):
            xs.sort()
            yield y, [(ceil(left_edge), floor(r)) for left_edge, r in zip(xs[::2], xs[1::2])]

    return runs_to_paths(spans())


def curves(d):
    tokens = re.findall(r"[A-Za-z]|[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[Ee][-+]?\d+)?", d)
    i = 0
    cmd = None
    parts = []
    pts = []
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        if cmd == "Z":
            if pts and pts[-1] != pts[0]:
                pts.append(pts[0])
            if pts:
                parts.append(pts)
            pts = []
            cmd = None
            continue
        if cmd not in ("M", "L", "Q", "C", "H", "V"):
            raise ValueError("unsupported path command " + str(cmd))
        n = {"M": 2, "Q": 4, "C": 6, "L": 2, "H": 1, "V": 1}[cmd]
        v = list(map(float, tokens[i : i + n]))
        i += n
        if cmd == "M":
            if pts:
                parts.append(pts)
            pts = [tuple(v)]
            cmd = "L"
        elif cmd == "L":
            pts.append(tuple(v))
        elif cmd == "H":
            pts.append((v[0], pts[-1][1]))
        elif cmd == "V":
            pts.append((pts[-1][0], v[0]))
        else:
            ctrl = [pts[-1], *zip(v[::2], v[1::2])]
            length = sum(dist(a, b) for a, b in zip(ctrl, ctrl[1:]))
            count = max(4, min(85, ceil(length**0.56 * 1.45)))
            for j in range(1, count + 1):
                t = j / count
                row = ctrl
                while len(row) > 1:
                    row = [
                        (x * (1 - t) + a * t, y * (1 - t) + b * t)
                        for (x, y), (a, b) in zip(row, row[1:])
                    ]
                pts.append(row[0])
    if pts:
        parts.append(pts)
    return parts


class Sheet:
    palette = PALETTE

    def __init__(self, role):
        self.role = role
        self.x, self.y, self.w, self.h = ZONES[role]
        self.ops = []

    def add(self, c, paths):
        if c not in self.palette:
            raise ValueError("invalid ink " + str(c))
        for path in paths:
            if not path:
                continue
            for x, y in path:
                if not (0 <= x < self.w and 0 <= y < self.h):
                    raise ValueError(f"{self.role} outside region {(x, y)}")
            # Bound each atomic trace. For long outlines repeat the common endpoint.
            while path:
                chunk = path[:440]
                out = [(a + self.x, b + self.y) for a, b in chunk]
                self.ops.append([c, out])
                if len(path) <= 440:
                    break
                path = path[439:]

    def shape(self, parts, c, w, fill):
        if fill:
            self.add(fill, interior(parts))
        if c is not None and w:
            w = round(w)
            if not 1 <= w <= 14:
                raise ValueError("unreasonable width")
            self.add(c, [expand(pts, w) for pts in parts if pts])

    def line(self, pts, c="ink", w=2):
        self.shape([list(pts)], c, w, None)

    def poly(self, pts, c="ink", w=2, fill=None):
        pts = list(pts)
        self.shape([pts + [pts[0]]], c, w, fill)

    def rect(self, x1, y1, x2, y2, c="ink", w=2, fill=None):
        self.poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], c, w, fill)

    def path(self, d, c="ink", w=2, fill=None):
        self.shape(curves(d), c, w, fill)

    def oval(self, cx, cy, rx, ry, c="ink", w=2, fill=None):
        n = max(14, round(6.5 * max(rx, ry) ** 0.54))
        self.poly(
            [(cx + rx * cos(i * 2 * pi / n), cy + ry * sin(i * 2 * pi / n)) for i in range(n)],
            c,
            w,
            fill,
        )

    def dash(self, a, b, step=12, space=7, c="mid", w=1):
        d = dist(a, b)
        if d == 0:
            return

        def at(t):
            return a[0] + t * (b[0] - a[0]) / d, a[1] + t * (b[1] - a[1]) / d

        t = 0
        while t < d:
            self.line([at(t), at(min(d, t + step))], c, w)
            t += step + space

    def text(self, x, y, s, size, c="ink", font="msyhbd.ttc", align="left"):
        # Translate installed font contours to connected pen gestures. No text is pasted.
        from sharedpointer.paint.captions import installed_font

        f = installed_font(font, size)
        g = f.getmask(s, mode="1")
        w, h = g.size
        if align == "center":
            x -= w // 2
        elif align == "right":
            x -= w

        def offsets():
            for j in range(h):
                spans = []
                left_edge = None
                for i in range(w + 1):
                    value = i < w and g[j * w + i] > 0
                    if value and left_edge is None:
                        left_edge = i
                    elif not value and left_edge is not None:
                        spans.append((x + left_edge, x + i - 1))
                        left_edge = None
                yield j + y, spans

        self.add(c, runs_to_paths(offsets()))
        return w, h


def validate(role, ops):
    x, y, w, h = ZONES[role]
    if not isinstance(ops, list) or not 0 < len(ops) <= 10000:
        raise ValueError("invalid stroke count")
    total = 0
    for c, pts in ops:
        if c not in PALETTE or not isinstance(pts, list) or not 1 <= len(pts) <= 440:
            raise ValueError("invalid stroke")
        total += len(pts)
        panels = set()
        for a, b in pts:
            if type(a) is not int or type(b) is not int or not (x <= a < x + w and y <= b < y + h):
                raise ValueError("outside assigned drawing panel")
            if role == "elevations" and 346 <= b - y < 420:
                raise ValueError("header reserved")
            if role == "details" and (745 <= a - x < 828 or 1573 <= a - x < 1656):
                raise ValueError("outside detail panels")
            if role == "details":
                panels.add((a - x) // 828)
            if role == "elevations":
                panels.add(int(b - y >= 420))
        if len(panels) > 1:
            raise ValueError("one stroke cannot span panels")
    if total > 300000:
        raise ValueError("too many points")
    return total
