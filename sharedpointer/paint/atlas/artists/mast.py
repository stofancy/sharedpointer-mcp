"""Running head for the J-16 recognition plate."""

from math import cos, radians, sin


def _designation(p):
    # Sloping stems and squared shoulders shared by the J, 1 and 6.
    p.path(
        "M 33 13 H 104 L 93 75 Q 88 103 60 103 H 30 "
        "Q 4 103 8 80 L 11 65 H 36 L 34 76 Q 33 82 40 82 H 58 "
        "Q 67 82 68 74 L 75 34 H 29 Z",
        None,
        fill="ink",
    )
    p.poly([(111, 52), (156, 52), (152, 72), (107, 72)], None, fill="ink")
    p.path("M 173 29 L 197 13 H 223 L 207 102 H 181 L 193 40 L 168 55 Z", None, fill="ink")
    p.path(
        "M 318 34 H 271 Q 263 34 262 42 L 261 48 "
        "Q 266 45 276 45 H 292 Q 320 45 316 67 L 313 80 "
        "Q 309 103 283 103 H 252 Q 226 103 230 79 L 237 40 "
        "Q 242 13 269 13 H 322 Z "
        "M 257 68 L 255 78 Q 254 84 261 84 H 280 Q 287 84 288 78 "
        "L 290 69 Q 291 63 284 63 H 265 Q 258 63 257 68 Z",
        None,
        fill="ink",
    )
    p.poly([(359, 13), (372, 13), (356, 103), (343, 103)], None, fill="blue")


def _device(p):
    # A banked twin-engine planform set in a broken azimuth ring.
    cx, cy = 2260, 58

    def radial(deg, r):
        a = radians(deg)
        return cx + r * cos(a), cy + r * sin(a)

    for a in range(0, 360, 90):
        p.line([radial(a + n, 45) for n in range(6, 85, 3)], "steel", 2)
    for a in range(0, 360, 90):
        p.line([radial(a, 39), radial(a, 52)], "blue", 3)

    half = [
        (0, -42),
        (2, -36),
        (3, -26),
        (4, -22),
        (6, -19),
        (9, -14),
        (10, -7),
        (27, 10),
        (27, 14),
        (11, 13),
        (10, 17),
        (18, 27),
        (18, 30),
        (8, 28),
        (8, 32),
        (4, 32),
        (4, 28),
        (2, 28),
        (1, 34),
        (0, 36),
    ]
    outline = half + [(-x, y) for x, y in reversed(half[1:-1])]
    s, c = sin(radians(29)), cos(radians(29))
    p.poly([(cx + c * x - s * y, cy + 2 + c * y + s * x) for x, y in outline], "ink", 1, "ink")


def stage1(p):
    _designation(p)
    p.text(401, 12, "歼-16  双座多用途战斗机", 55)
    p.text(2342, 19, "外形识别手册", 43)
    p.text(2687, 24, "图版", 30)
    p.text(2856, 35, "01", 64, "ink", "arialbd.ttf", "right")
    _device(p)


def stage2(p):
    p.text(404, 83, "SHENYANG J-16   /   TWIN-SEAT MULTIROLE FIGHTER", 24, "mid", "consolab.ttf")
    p.text(2342, 82, "AIRCRAFT RECOGNITION", 23, "mid", "consolab.ttf")
    p.text(2687, 78, "PLATE", 22, "mid", "consolab.ttf")
    p.text(2986, 35, "01", 64, "mid", "arialbd.ttf", "right")
    p.line([(2644, 17), (2644, 99)], "light", 2)
    p.poly([(2885, 25), (2892, 25), (2879, 92), (2872, 92)], None, fill="blue")
