"""Aft three-quarter view of one nozzle. All coordinates are local pencil paths."""

from math import cos, pi, sin


def _ring(x, radius, a):
    # Angle measured from the crown, over the near side to the keel.
    u, v = x - 0.65 * radius * sin(a), -radius * cos(a)
    return u - 0.105 * v, 119 + 0.105 * u + v


def _arc(x, r, a=0, b=pi, n=36):
    return [_ring(x, r, a + (b - a) * j / n) for j in range(n + 1)]


def _band(p, left, right, a, b, color, n=22):
    p.poly(_arc(*left, a, b, n) + _arc(*right, b, a, n), c=None, fill=color)


EDGE = [
    (9, 10),
    (7, 35),
    (11, 55),
    (7, 84),
    (10, 109),
    (7, 134),
    (11, 161),
    (7, 190),
    (11, 215),
    (9, 232),
]


def _edge(a):
    y = 121 - 111 * cos(a)
    for (x0, y0), (x1, y1) in zip(EDGE, EDGE[1:]):
        if y <= y1:
            return (x0 + (x1 - x0) * (y - y0) / (y1 - y0), y)


def _skin(p, a, b, color):
    start, end = _edge(a), _edge(b)
    p.poly(
        [start] + [pt for pt in EDGE if start[1] < pt[1] < end[1]] + [end] + _arc(149, 112, b, a),
        c=None,
        fill=color,
    )


def _shell(p):
    _skin(p, 0, pi, "light")
    _skin(p, 0, 0.30, "mid")
    _skin(p, 0.55, 0.81, "paper")
    _skin(p, 1.62, 2.48, "steel")
    _skin(p, 2.48, pi, "mid")
    _skin(p, 2.83, pi, "ink")
    # The narrow collars follow the curvature of the nacelle.
    _band(p, (141, 112), (207, 112), 0, pi, "ink")
    _band(p, (143, 112), (153, 112), 0, pi, "paper")
    _band(p, (155, 107), (178, 107), 0, pi, "mid")
    _band(p, (155, 107), (178, 107), 0.49, 1.5, "light")
    _band(p, (155, 107), (178, 107), 0.63, 0.79, "paper")
    _band(p, (155, 107), (178, 107), 1.77, 2.45, "steel")
    _band(p, (182, 112), (203, 112), 0, pi, "light")
    _band(p, (182, 112), (203, 112), 0.48, 0.87, "paper")
    _band(p, (182, 112), (203, 112), 1.63, 2.48, "steel")
    _band(p, (182, 112), (203, 112), 2.48, pi, "mid")
    _band(p, (143, 112), (153, 112), 1.6, pi, "mid")
    for x in (141, 153, 181, 204):
        p.line(_arc(x, 112), w=2)
    for a, y in ((0, 10), (pi, 232)):
        p.line(
            [
                (9, y),
                _ring(141, 112, a),
                _ring(154, 112, a),
                _ring(155, 108, a),
                _ring(178, 108, a),
                _ring(181, 112, a),
                _ring(211, 112, a),
            ],
            w=3,
        )
    p.line(EDGE, w=1)


STEP = pi / 9


def _petal(j, t, f):
    # t runs down the plate and f measures the width of one overlap.
    return _ring(207 + 186 * t, 112 - 13 * t, STEP * (j + f))


def _strip(j, coords):
    return [_petal(j, t, f) for t, f in coords]


def _plates(p):
    _band(p, (205, 112), (395, 99), 0, pi, "ink", 54)
    face = (
        (0, 0.14),
        (0.06, 0.04),
        (0.71, 0.06),
        (0.96, 0.12),
        (1, 0.20),
        (1, 0.84),
        (0.97, 0.91),
        (0.69, 0.98),
        (0.11, 0.96),
        (0.02, 0.85),
        (0, 0.84),
    )
    glint = ((0.04, 0.18), (0.11, 0.09), (0.70, 0.12), (0.92, 0.18), (0.56, 0.26), (0.11, 0.29))
    bevel = (
        (0.03, 0.70),
        (0.24, 0.78),
        (0.71, 0.75),
        (0.98, 0.67),
        (0.97, 0.87),
        (0.7, 0.93),
        (0.13, 0.91),
        (0.03, 0.82),
    )
    for points, colors in (
        (face, ("mid", "light", "paper", "light", "light", "steel", "steel", "mid", "mid")),
        (bevel, ("light", "mid", "light", "mid", "mid", "mid", "mid", "ink", "ink")),
        (glint, ("light", "paper", "ice", "paper", "paper", "ice", "light", "steel", "light")),
    ):
        for j, c in enumerate(colors):
            p.poly(_strip(j, points), c=None, fill=c)
    for j in range(9):
        p.poly(_strip(j, face), w=1)
    for j in (0, 8):
        f = 0 if j == 0 else 1
        p.line([_petal(j, 0, f), _petal(j, 1, f)], w=3)


def _mouth(p):
    # Offset ellipses show only the visible inside lip and its receding shadow.
    p.poly(_arc(395, 99, 0, 2 * pi, 72), w=3, fill="mid")
    for j in range(18):
        a, b = STEP * (j + 0.04), STEP * (j + 0.96)
        color = (
            "paper"
            if j in (1, 2, 3, 12, 13)
            else "light"
            if j in (0, 4, 5, 9, 10, 11, 14, 17)
            else "mid"
        )
        _band(p, (395, 98), (395, 91), a, b, color, 5)
    p.poly(_arc(395, 90, 0, 2 * pi, 72), w=2, fill="ink")
    # Foreshortened wall, with a broad dark band across the crown.
    for j in range(3, 17):
        a, b = STEP * (j + 0.02), STEP * (j + 0.98)
        color = "mid" if 6 <= j <= 14 else "ink"
        _band(p, (381, 65), (395, 87), a, b, color, 6)
    p.poly(_arc(381, 65, 0, 2 * pi, 64), w=3, fill="ink")


def stage1(p):
    _shell(p)
    _plates(p)
    _mouth(p)


def _fasteners(p):
    for x, r, c in (
        (134, 112, "mid"),
        (148, 112, "ink"),
        (162, 107, "ink"),
        (175, 107, "light"),
        (187, 112, "paper"),
        (199, 112, "ink"),
    ):
        p.line(_arc(x, r, 0.14, pi - 0.16), c=c, w=1)
    for a in (0.32, 0.88, 1.52, 2.24, 2.80):
        p.line([_edge(a), _ring(141, 112, a)], w=1)
    for a in (0.82, 1.68, 2.42):
        p.line([(12, 121 - 111 * cos(a)), _ring(132, 112, a)], c="paper", w=1)
    p.path("M 17 86 L 54 89 L 50 112 L 45 117 L 15 114 Z", w=1)
    p.path("M 21 90 L 49 92 M 20 110 L 41 112", c="mid", w=1)
    for x, y in ((21, 95), (46, 97), (20, 106), (44, 107)):
        p.oval(x, y, 1.3, 1.3, w=1)
    for j in range(1, 9):
        a = j * STEP
        p.line([_ring(154, 107, a), _ring(179, 107, a)], w=1)
        p.line([_ring(182, 112, a), _ring(204, 112, a)], w=1)
    for j in range(9):
        a = (j + 0.5) * STEP
        p.oval(*_ring(193, 112, a), 1.9, 1.6, w=1)
        p.oval(*_ring(127, 112, a), 1.4, 1.4, w=1)


def _ribs(p):
    for j in range(1, 8):
        p.line(
            _strip(
                j,
                [
                    (0.035, 0.30),
                    (0.075, 0.22),
                    (0.14, 0.22),
                    (0.17, 0.36),
                    (0.71, 0.35),
                    (0.91, 0.29),
                    (0.96, 0.32),
                    (0.96, 0.64),
                    (0.88, 0.70),
                    (0.17, 0.68),
                    (0.14, 0.80),
                    (0.09, 0.80),
                    (0.035, 0.67),
                    (0.035, 0.30),
                ],
            ),
            w=1,
        )
        p.line(_strip(j, [(0.78, 0.07), (0.86, 0.27), (0.86, 0.70), (0.79, 0.95)]), w=1)
        p.oval(*_petal(j, 0.102, 0.50), 2.2, 2, w=1)
    for j in range(9):
        p.line(
            _strip(j, [(0.06, 0.06), (0.52, 0.08), (0.86, 0.11)]),
            c="paper" if j < 6 else "light",
            w=1,
        )
    for j in range(9):
        p.line(
            _strip(j, [(0.16, 0.45), (0.52, 0.44), (0.77, 0.46)]), c="mid" if j < 5 else "ink", w=1
        )
    for j in (3, 4, 5, 6):
        p.line(_strip(j, [(0.19, 0.52), (0.48, 0.50), (0.69, 0.49)]), c="paper", w=1)
    for j in (3, 4, 5, 6):
        p.line(_strip(j, [(0.91, 0.43), (0.91, 0.59)]), w=2)
    for j in (2, 3, 4, 5, 6, 7):
        p.line(_strip(j, [(0.32, 0.81), (0.58, 0.80), (0.70, 0.78)]), c="light", w=1)
    for j in range(1, 9):
        p.line(_strip(j, [(0.27, 0), (0.65, 0), (0.78, 0)]), c="mid", w=1)


def _lip(p):
    for j in range(18):
        a = STEP * j
        p.line([_ring(395, 99, a), _ring(395, 90, a)], w=2)
    for j in range(5, 17):
        a = STEP * j
        p.line([_ring(381, 65, a), _ring(395, 88, a)], w=2)
    for j in range(5, 17):
        a = STEP * j
        p.line(
            [_ring(382, 67, a + 0.048), _ring(394, 85, a + 0.048)],
            c="light" if j < 13 else "mid",
            w=1,
        )
    for j in range(10):
        a = pi * (j + 0.5) / 5
        p.line([_ring(374, 47, a), _ring(379, 58, a)], c="mid", w=1)
    for x, r, a, b, c, w in (
        (395, 96, 0, 1.55, "paper", 1),
        (395, 96, 2.67, 5.83, "light", 1),
        (395, 87, 0.80, 5.91, "mid", 1),
        (394, 84, 2.15, 5.01, "ink", 1),
        (390, 78, 2.28, 5.36, "ink", 2),
        (389, 76, 2.11, 4.88, "light", 1),
        (389, 76, 4.88, 6.28, "mid", 1),
        (389, 75, 4.15, 4.85, "steel", 1),
        (384, 70, 2.73, 5.32, "ink", 1),
        (381, 64, 0.18, 6.23, "mid", 2),
        (381, 63, 2.66, 4.76, "light", 1),
        (379, 58, 0.24, 6.12, "mid", 1),
        (374, 47, 0, 2 * pi, "mid", 1),
        (374, 45, 2.80, 5.33, "mid", 1),
        (368, 32, 1.58, 5.89, "mid", 1),
        (365, 19, 2.77, 5.94, "mid", 1),
    ):
        p.line(_arc(x, r, a, b, 58), c=c, w=w)


def stage2(p):
    _fasteners(p)
    _ribs(p)
    _lip(p)
    p.text(355, 8, "叠层调节瓣", 19)
    p.line([(454, 33), (325, 33), (265, 93)], c="blue", w=1)
    p.oval(265, 93, 3, 3, c="blue", w=1, fill="blue")
