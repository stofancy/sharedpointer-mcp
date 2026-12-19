"""Axial aft elevation. Dimensions are local to the 736 by 411 panel."""

import re
from math import cos, pi, sin

CX = 368
EX = 65
EY = 234


class _Side:
    """Use positive distances from the centre for either side of the airframe."""

    def __init__(self, p, sign):
        self.p = p
        self.sign = sign

    def x(self, d):
        return CX + self.sign * d

    def line(self, *xy, c="ink", w=1):
        self.p.line([(self.x(d), y) for d, y in xy], c=c, w=w)

    def poly(self, *xy, c="ink", w=1, fill=None):
        self.p.poly([(self.x(d), y) for d, y in xy], c=c, w=w, fill=fill)

    def path(self, data, c="ink", w=2, fill=None):
        cmd = re.sub(r"(\d+) (\d+)", lambda m: f"{self.x(int(m[1]))} {m[2]}", data)
        self.p.path(cmd, c=c, w=w, fill=fill)


def _wing(s):
    # Anhedral outer panels with the empty launch rails in end projection.
    s.path(
        "M 23 162 Q 53 181 98 186 L 155 194 L 354 220 "
        "L 354 226 L 216 216 L 155 212 Q 122 211 106 234 "
        "L 70 244 L 28 228 Z",
        w=3,
        fill="paper",
    )
    s.path(
        "M 37 179 Q 81 191 137 198 L 352 223 L 211 214 L 154 210 "
        "Q 123 208 104 229 L 80 239 L 36 218 Z",
        c=None,
        fill="light",
    )
    s.path("M 98 207 L 145 206 L 238 215 L 160 210 Q 121 207 105 231 Z", c=None, fill="steel")
    s.poly(
        (348, 219),
        (359, 219),
        (362, 221),
        (362, 225),
        (359, 227),
        (348, 227),
        (346, 225),
        (346, 221),
        w=2,
        fill="light",
    )
    for d, y, h in ((266, 220, 7), (205, 216, 9), (155, 212, 11)):
        s.poly(
            (d - 4, y - 1),
            (d + 4, y),
            (d + 3, y + h - 1),
            (d - 2, y + h),
            (d - 4, y + h - 2),
            w=2,
            fill="light",
        )


def _fin(s):
    # Near-vertical fins. The curved inner face widens only at the fillet.
    s.path(
        "M 87 192 Q 100 165 102 137 L 109 74 L 111 66 L 118 66 "
        "L 120 72 L 117 148 L 117 172 L 122 193 Z",
        w=3,
        fill="paper",
    )
    s.path(
        "M 113 70 L 117 70 L 114 157 L 117 188 L 95 188 Q 103 167 105 139 Z", c=None, fill="light"
    )
    s.path("M 117 78 L 115 155 L 117 187 L 107 183 L 112 140 Z", c=None, fill="steel")
    s.poly((111, 73), (112, 68), (117, 68), (118, 73), (118, 79), (111, 79), c=None, fill="mid")
    # The ventral fins are splayed farther out than the fin tips above.
    s.path("M 86 251 L 104 237 L 113 276 L 126 317 L 120 319 L 96 282 Z", w=3, fill="light")
    s.poly((101, 256), (108, 268), (123, 316), (118, 311), (105, 282), c=None, fill="steel")


def _tailplane(s):
    # The stabilator passes in front of the wing, leaving a sliver of sky
    # between their outer edges.
    s.path(
        "M 87 189 Q 111 177 146 183 L 213 194 L 218 197 L 216 199 L 148 195 L 118 197 L 93 205 Z",
        w=2,
        fill="paper",
    )
    s.path(
        "M 94 193 Q 119 186 146 188 L 214 197 L 150 193 L 114 196 L 94 202 Z", c=None, fill="light"
    )
    s.poly(
        (95, 199), (115, 192), (132, 191), (158, 193), (117, 195), (95, 202), c=None, fill="steel"
    )


def _spine(p):
    # Just the crown of the tandem hood can be seen above the dorsal fairing.
    p.path("M 333 175 Q 336 128 368 128 Q 400 128 403 175 L 395 184 L 341 184 Z", w=3, fill="steel")
    p.path("M 338 163 Q 343 131 368 131 Q 387 131 395 150 Q 360 133 338 163 Z", c=None, fill="ice")
    p.path("M 343 150 Q 351 131 372 132 Q 353 137 343 150 Z", c=None, fill="paper")
    p.path("M 354 158 L 357 143 Q 368 139 379 143 L 382 158 Z", w=2, fill="mid")
    p.path(
        "M 294 191 Q 319 186 336 164 Q 343 151 368 151 "
        "Q 393 151 400 164 Q 417 186 442 191 L 450 235 "
        "Q 424 258 397 257 L 387 263 Q 368 267 349 263 "
        "L 339 257 Q 312 258 286 235 Z",
        w=3,
        fill="light",
    )
    p.path(
        "M 315 188 Q 326 183 338 165 Q 348 153 368 153 "
        "Q 391 153 400 168 Q 408 180 421 188 "
        "Q 368 172 315 188 Z",
        c=None,
        fill="paper",
    )
    p.path(
        "M 312 211 Q 368 236 424 211 L 417 250 L 396 255 "
        "L 386 261 Q 368 266 350 261 L 339 255 L 319 250 Z",
        c=None,
        fill="steel",
    )
    p.path("M 334 237 Q 368 249 402 237 L 392 254 Q 368 263 344 254 Z", c=None, fill="mid")


def _nacelle(s):
    # A rectangular lower duct blends into each round engine bay.
    s.path(
        "M 24 211 L 48 189 Q 72 180 95 191 Q 109 198 110 221 "
        "L 107 265 L 99 280 L 50 276 L 38 270 L 29 252 Z",
        w=3,
        fill="light",
    )
    s.path("M 29 212 Q 53 177 90 191 Q 101 196 105 206 Q 69 190 29 219 Z", c=None, fill="paper")
    s.path("M 33 235 L 104 216 L 105 261 L 98 277 L 53 274 L 40 268 Z", c=None, fill="steel")
    s.path("M 39 255 L 101 247 L 98 267 L 88 274 L 53 271 Z", c=None, fill="mid")
    s.path(
        "M 84 191 L 103 179 Q 114 176 120 182 L 121 210 Q 113 215 107 230 L 101 213 Z",
        w=2,
        fill="light",
    )
    s.poly(
        (105, 183), (115, 182), (118, 186), (118, 208), (108, 218), (106, 202), c=None, fill="steel"
    )


def _nozzle_base(p, x):
    p.oval(x, EY, 38, 38, w=3, fill="light")
    p.oval(x, EY, 34, 34, w=2, fill="mid")
    p.oval(x, EY, 26, 26, w=2, fill="ink")
    p.oval(x, EY, 23, 23, c="light", w=1, fill="mid")
    p.oval(x, EY, 19, 19, w=2, fill="ink")


def _boom(p):
    # The stinger's base obscures a little of the saddle between the engines.
    p.path(
        "M 343 198 Q 346 174 368 174 Q 390 174 393 198 "
        "L 390 221 Q 385 235 368 235 Q 351 235 346 221 Z",
        w=3,
        fill="light",
    )
    p.path(
        "M 346 198 Q 351 176 368 176 Q 384 176 390 198 Q 368 185 346 198 Z", c=None, fill="paper"
    )
    p.path("M 347 211 Q 368 229 389 211 L 386 222 Q 368 244 350 222 Z", c=None, fill="steel")
    p.oval(CX, 198, 15, 15, w=2, fill="paper")
    p.oval(CX, 198, 10, 10, w=2, fill="light")


def stage1(p):
    sides = [_Side(p, sign) for sign in (-1, 1)]
    for s in sides:
        _wing(s)
        _fin(s)
        _tailplane(s)
    _spine(p)
    for s in sides:
        _nacelle(s)
        _nozzle_base(p, s.x(EX))
    _boom(p)


def _panels(s):
    # Cap, hinge line and joint breaks on the rudder.
    s.line((110, 80), (118, 80))
    s.line((113, 83), (109, 143), (104, 176))
    s.line((110, 88), (114, 88), (112, 124), (106, 124), c="mid")
    s.line((106, 133), (116, 134), c="mid")
    s.line((101, 160), (115, 161))
    s.line((110, 143), (113, 143), (112, 157), (108, 156), c="mid")
    s.line((116, 91), (114, 149), (114, 173), c="paper")
    s.line((106, 145), (101, 171), (97, 179), c="paper", w=2)
    s.line((112, 69), (116, 69), c="ice", w=2)
    s.line((110, 82), (117, 82), c="red", w=2)
    # Tailplane panels and the narrow lip above the wing's lower surface.
    s.line((122, 188), (149, 188), (201, 196))
    s.line((137, 183), (139, 194), c="mid")
    s.line((168, 187), (170, 194), c="mid")
    s.line((126, 201), (168, 204), (272, 216), (345, 223))
    s.line((129, 205), (162, 207), (241, 216), c="mid")
    s.line((213, 204), (282, 213), (342, 220), c="paper")
    for d, y, h in (
        (150, 196, 15),
        (192, 200, 13),
        (215, 203, 12),
        (262, 209, 10),
        (306, 215, 7),
        (336, 219, 6),
    ):
        s.line((d, y), (d + 3, y + h))
    for d, y, h in ((266, 220, 7), (205, 216, 9), (155, 212, 11)):
        s.line((d - 2, y + 1), (d, y + h - 3), (d + 2, y + h - 3))
        s.line((d + 2, y + 2), (d + 2, y + h - 4), c="paper")
    s.line((350, 220), (350, 226))
    s.line((353, 222), (358, 222), c="red" if s.sign < 0 else "blue", w=2)
    # Ventral fin and aft fuselage fairings.
    s.line((104, 275), (120, 315))
    s.line((112, 301), (118, 300), c="mid")
    s.line((107, 263), (110, 279), (118, 305), c="paper")
    s.line((103, 190), (109, 187), (118, 187))
    s.line((115, 190), (115, 204), (110, 211), c="paper")
    s.line((105, 197), (111, 195), (111, 204), (108, 207))
    s.line((109, 213), (106, 221), (105, 247), (99, 262))
    s.line((105, 251), (102, 264), (97, 275), (75, 274))
    s.line((93, 261), (89, 270), (82, 272), c="light")
    s.line((45, 267), (54, 272), (68, 273), c="light")
    s.line((33, 199), (41, 191), (56, 188), c="mid")
    s.line((25, 182), (38, 181), (45, 185), c="mid")
    s.line((24, 187), (34, 187), (37, 190))
    s.line((23, 226), (27, 241), (32, 253))
    s.line((22, 235), (24, 247), (27, 251), c="paper")


def _petals(p, x):
    # Paired lines distinguish the rim, the overlapping leaves and their
    # recessed liner. The flameholder rings stay dark inside the throat.
    def polar(r, a):
        return x + r * cos(a), EY + r * sin(a)

    pitch = 2 * pi / 18
    angles = [(i + 0.25) * pitch for i in range(18)]
    for a in angles:
        p.line(
            [polar(34, a), polar(30, a + 0.035), polar(26, a + 0.10), polar(26, a + pitch + 0.10)],
            w=1,
        )
        p.line([polar(23, a + 0.09), polar(19, a + 0.14)], w=1)
    for a in angles:
        p.line(
            [
                polar(32, a + 0.07),
                polar(29, a + 0.11),
                polar(28, a + 0.18),
                polar(28, a + pitch - 0.025),
            ],
            c="light",
            w=1,
        )
    for a in angles[::2]:
        p.line([polar(36, a), polar(36, a + 0.16)], c="ink", w=1)
    for a in angles[9:]:
        p.line([polar(33, a + 0.14), polar(31, a + 0.17), polar(30, a + 0.26)], c="paper", w=1)
    for a in angles[::2]:
        p.line([polar(6, a + 0.14), polar(16, a + 0.14)], c="mid", w=1)
    for r in (6, 11, 16):
        p.oval(x, EY, r, r, c="mid", w=1)
    for start, end in ((9, 12), (13, 16)):
        p.line([polar(36, i * pitch / 2) for i in range(2 * start, 2 * end + 1)], c="ice", w=1)


def _centre_details(p):
    p.path("M 339 156 Q 348 133 367 133 Q 386 133 396 155", w=1)
    p.path("M 345 150 Q 351 139 361 137", c="paper", w=2)
    p.path("M 360 149 L 360 145 Q 368 142 376 145 L 376 149 Z", w=1, fill="ink")
    p.path("M 331 176 Q 367 145 405 176", c="mid", w=1)
    p.path("M 340 179 Q 368 159 396 179", w=1)
    p.path("M 350 184 Q 368 172 386 184", c="mid", w=1)
    p.line([(359, 191), (367, 189), (373, 190)], c="paper", w=2)
    p.line([(359, 200), (377, 200)], w=1)
    p.line([(362, 203), (374, 203)], c="mid", w=1)
    p.line([(346, 201), (352, 204), (353, 211)], w=1)
    p.line([(390, 201), (384, 204), (383, 211)], w=1)
    p.path("M 349 214 Q 368 231 387 214", w=1)
    p.path("M 350 241 Q 368 248 386 241", c="paper", w=1)
    p.path("M 348 252 Q 368 261 388 252", w=1)
    p.line([(364, 178), (371, 178)], c="red", w=2)


def _labels(p):
    p.text(CX, 22, "双垂尾", 20, c="ink", align="center")
    p.line([(254, 88), (295, 47), (441, 47), (482, 88)], c="blue", w=1)
    p.line([(368, 224), (368, 312), (410, 354), (471, 354)], c="blue", w=1)
    for x, y in ((254, 88), (482, 88), (368, 224)):
        p.oval(x, y, 4, 4, c="blue", w=1, fill="blue")
        p.oval(x, y, 1, 1, c="paper", w=1, fill="paper")
    p.text(442, 329, "尾锥", 20, c="ink", align="center")


def stage2(p):
    for sign in (-1, 1):
        s = _Side(p, sign)
        _panels(s)
        _petals(p, s.x(EX))
    _centre_details(p)
    _labels(p)
