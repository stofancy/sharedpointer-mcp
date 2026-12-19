"""Nose undercarriage, viewed obliquely along the common axle."""

from math import cos, radians, sin

FAR = (163, 170, 0.95)
NEAR = (302, 192, 1)


def _arc(x, y, a, b, start, end):
    n = max(5, round(abs(end - start) / 5))
    return [
        (x + a * cos(t), y + b * sin(t))
        for t in (radians(start + (end - start) * i / n) for i in range(n + 1))
    ]


def _tyre(p, x, y, scale):
    a, b = 51 * scale, 76 * scale
    u, v = x - 54 * scale, y - 8 * scale
    # The two tangencies are perpendicular to the projected axle in wheel space.
    back = _arc(u, v, a, b, 96, 276)
    front = _arc(x, y, a, b, 276, 456)
    p.poly(back + front, w=3, fill="ink")
    p.poly(
        _arc(u + 1, v + 1, a - 2, b - 2, 146, 275) + _arc(x - 4, y, a - 1, b - 1, 275, 165),
        c=None,
        fill="mid",
    )
    p.poly(
        _arc(u + 3, v + 2, a - 2, b - 2, 218, 259) + _arc(x - 8, y, a - 2, b - 2, 259, 222),
        c=None,
        fill="light",
    )
    # A turned shoulder and rolled silver rim frame the wheel disc.
    p.oval(x, y, a, b, w=2, fill="ink")
    p.poly(
        _arc(x, y, a - 2, b - 2, 159, 312) + _arc(x + 2, y + 4, a - 6, b - 6, 305, 176),
        c=None,
        fill="mid",
    )
    p.oval(x, y, 30 * scale, 45 * scale, w=2, fill="light")
    p.oval(x, y, 27 * scale, 41 * scale, w=1, fill="mid")
    p.oval(x - 2, y - 1, 24 * scale, 37 * scale, w=1, fill="steel")
    p.oval(x - 2, y - 1, 21 * scale, 33 * scale, w=1, fill="light")
    p.oval(x, y, 12 * scale, 19 * scale, w=1, fill="mid")
    p.oval(x + 4, y + 1, 10 * scale, 16 * scale, w=2, fill="paper")
    p.oval(x + 6, y + 1, 7 * scale, 12 * scale, w=1, fill="steel")


def _bay(p):
    p.path(
        "M 13 7 L 469 7 L 465 16 L 468 25 L 462 38 Q 330 42 218 38 L 119 33 L 15 23 L 18 16 Z",
        w=1,
        fill="light",
    )
    p.path("M 17 18 L 116 23 L 256 23 L 467 15 L 464 35 Q 226 47 15 23 Z", c=None, fill="steel")
    p.path("M 106 12 L 141 31 L 316 39 L 371 15 L 234 18 Z", w=2, fill="mid")
    p.path("M 155 20 L 194 32 L 300 36 L 342 20 L 233 23 Z", c=None, fill="ink")
    p.path("M 15 23 L 119 33 L 218 38 Q 330 42 462 38", w=3)
    p.path("M 25 12 L 90 17 L 115 24 M 378 14 L 460 11", c="paper", w=2)


def _leg(p):
    # Drag stay, eye, sliding barrel and the folded torque links.
    p.path("M 353 29 L 376 29 L 375 44 L 361 52 L 350 47 Z", fill="steel")
    p.path("M 215 97 L 357 35 Q 372 32 369 46 L 224 116 Z", w=3, fill="light")
    p.path("M 223 106 L 361 43 L 365 46 L 222 114 Z", c=None, fill="steel")
    p.path("M 226 99 L 355 41", c="paper", w=3)
    p.path("M 279 66 L 327 44 L 336 64 L 288 87 Z", fill="light")
    p.path("M 287 80 L 332 58 L 334 63 L 289 84 Z", c=None, fill="mid")
    p.oval(362, 41, 9, 10, w=2, fill="light")
    p.path("M 191 19 L 238 22 L 236 68 L 229 83 L 199 80 L 191 65 Z", w=3, fill="light")
    p.path("M 217 22 L 236 25 L 234 66 L 227 79 L 216 78 Z", c=None, fill="steel")
    p.path("M 196 23 L 205 25 L 205 75 L 199 72 Z", c=None, fill="paper")
    p.path("M 197 75 L 227 77 L 222 135 L 191 131 Z", fill="paper")
    p.path("M 211 79 L 225 79 L 219 133 L 204 131 Z", c=None, fill="steel")
    p.path("M 211 83 L 209 123", c="ice", w=3)
    p.path("M 188 60 L 236 63 L 236 79 L 190 76 Z", fill="mid")
    p.path("M 191 63 L 216 65 L 215 75 L 192 73 Z", c=None, fill="light")
    p.path(
        "M 186 121 L 224 124 L 228 165 L 237 175 L 227 199 L 183 192 Q 177 188 181 173 Z",
        w=3,
        fill="light",
    )
    p.path("M 209 124 L 222 127 L 225 170 L 211 183 L 198 177 Z", c=None, fill="steel")
    p.path(
        "M 190 66 L 154 80 Q 146 84 155 93 L 190 142 L 203 130 L 168 91 L 200 79 Z", fill="light"
    )
    p.path(
        "M 158 87 L 168 88 L 194 76 L 189 72 Z M 161 93 L 192 126 L 189 131 Z", c=None, fill="steel"
    )
    p.oval(159, 87, 9, 9, w=2, fill="mid")
    p.oval(195, 71, 9, 9, w=2, fill="light")
    p.oval(192, 132, 10, 10, w=2, fill="light")
    p.path("M 163 154 L 217 163 L 217 196 L 163 187 C 149 186 149 154 163 154 Z", fill="mid")
    p.path("M 161 156 L 211 164 L 211 173 L 155 165 Z", c=None, fill="light")
    p.path("M 164 159 L 178 161", c="paper", w=2)
    p.path("M 159 180 L 182 184 L 179 188 L 164 185 Z", c=None, fill="steel")
    p.oval(183, 174, 11, 17, w=2, fill="steel")
    p.oval(186, 174, 8, 12, w=1, fill="light")


def stage1(p):
    _bay(p)
    _tyre(p, *FAR)
    _rubber(p, *FAR)
    _leg(p)
    _tyre(p, *NEAR)


def _rubber(p, x, y, scale):
    a, b = 51 * scale, 76 * scale
    u, v = x - 54 * scale, y - 8 * scale
    for k in (10, 25, 40):
        p.line(_arc(u + k * scale, v + k * scale * 0.15, a - 1, b - 1, 103, 162), "mid", 1)
        p.line(_arc(u + k * scale, v + k * scale * 0.15, a, b, 135, 273), "ink", 3)
        p.line(_arc(u + (k + 2) * scale, v + k * scale * 0.15, a, b, 119, 163), "mid", 1)
        p.line(_arc(u + (k + 2) * scale, v + k * scale * 0.15, a, b, 169, 259), "light", 1)
    p.line(_arc(x, y, a - 2, b - 3, 25, 157), "mid", 1)
    p.line(_arc(x, y, a - 4, b - 5, 188, 247), "light", 1)
    p.line(_arc(x, y, a - 10, b - 14, 175, 313), "mid", 1)
    p.line(_arc(x, y, a - 14, b - 20, 41, 130), "mid", 1)
    p.line(_arc(x, y, 32 * scale, 48 * scale, 110, 439), "mid", 1)
    for t in range(225, 254, 4):
        p.line(
            [_arc(x, y, a - 13, b - 18, t, t + 1)[0], _arc(x, y, a - 17, b - 24, t, t + 1)[0]],
            "mid",
            1,
        )


def _metal(p, x, y, scale):
    # All details use the same foreshortening as the rim.
    p.line(_arc(x, y, 29 * scale, 43 * scale, 151, 305), "paper", 2)
    p.line(_arc(x, y, 26 * scale, 40 * scale, -27, 113), "ice", 2)
    p.line(_arc(x - 2, y - 1, 22 * scale, 34 * scale, 37, 136), "paper", 2)
    p.line(_arc(x + 6, y + 1, 5 * scale, 10 * scale, 176, 304), "ice", 2)
    p.path(f"M {x + 3} {y - 2} L {x + 8} {y - 6} L {x + 10} {y - 2}", c="paper", w=1)
    p.line([(x + 3, y + 6), (x + 9, y + 4)], "ink", 1)
    vents = [
        (x - 2 + 17 * scale * cos(radians(t)), y - 1 + 26 * scale * sin(radians(t)))
        for t in range(0, 360, 36)
    ]
    for a, b in vents:
        p.oval(a, b, 2.8 * scale, 4.4 * scale, w=1, fill="ink")
    for a, b in vents:
        p.line([(a - 2, b + 4), (a, b + 5), (a + 2, b + 4)], "paper", 1)
    for t in range(18, 360, 36):
        a, b = x - 2 + 17 * scale * cos(radians(t)), y - 1 + 26 * scale * sin(radians(t))
        p.line([(a - 1, b), (a, b + 1)], "ink", 2)


def _fittings(p):
    p.path(
        "M 36 8 L 44 25 M 75 8 L 92 30 M 128 9 L 138 15 L 204 18 "
        "M 365 8 L 345 16 M 400 8 L 381 39 M 434 8 L 412 39",
        w=1,
    )
    p.path("M 16 19 L 114 27 L 139 27 M 380 31 L 463 29", c="light", w=1)
    for x, y in (
        (56, 20),
        (79, 22),
        (101, 24),
        (124, 26),
        (390, 35),
        (410, 34),
        (430, 34),
        (450, 33),
    ):
        p.oval(x, y, 1, 1, w=1)
    p.path(
        "M 287 63 L 297 82 M 321 49 L 329 66 M 239 90 L 247 103 "
        "M 244 87 L 252 100 M 345 43 L 351 54",
        w=1,
    )
    p.path("M 296 63 L 319 53", c="paper", w=2)
    p.path("M 320 72 Q 284 94 238 111 L 232 110 L 230 105", w=2)
    p.path(
        "M 156 23 Q 153 40 169 41 L 193 42 M 163 23 Q 161 35 172 35 "
        "L 192 36 M 183 25 L 180 64 L 189 68",
        w=2,
    )
    p.path(
        "M 200 30 L 235 32 L 236 40 L 198 38 Z "
        "M 221 43 L 220 61 M 228 44 L 227 61 M 198 58 L 235 61 "
        "M 203 68 L 231 70 M 202 83 L 224 85 M 215 90 L 213 120",
        w=1,
    )
    p.path("M 233 44 C 247 46 243 64 241 77 L 231 97 Q 222 109 223 118", w=2)
    p.path("M 200 46 L 199 55 M 210 66 L 213 66 M 196 99 L 194 114", c="paper", w=2)
    for x, y in ((362, 41), (159, 87), (195, 71), (192, 132), (186, 174)):
        p.oval(x, y, 4, 5, w=1, fill="steel")
        p.line([(x - 2, y - 1), (x + 1, y - 3)], "paper", 1)
        p.line([(x, y + 1), (x + 1, y)], "ink", 1)
    p.path("M 170 101 L 188 121 M 170 82 L 185 75 M 188 146 L 187 154", c="paper", w=2)


def stage2(p):
    # Only the left half of the inner rim clears the axle fork.
    p.line(_arc(163, 170, 27, 41, 95, 282), "paper", 2)
    for t in range(72, 306, 36):
        a, b = 161 + 16 * cos(radians(t)), 169 + 25 * sin(radians(t))
        p.oval(a, b, 2.5, 4, w=1, fill="ink")
        p.line([(a - 2, b + 4), (a, b + 5), (a + 2, b + 4)], "paper", 1)
    _fittings(p)
    _rubber(p, *NEAR)
    _metal(p, *NEAR)
    p.text(376, 131, "并列双轮", 20)
    p.line([(458, 157), (369, 157), (341, 185)], "blue", 2)
    p.oval(341, 185, 4, 4, c="blue", w=1, fill="blue")
