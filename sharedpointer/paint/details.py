"""Three J-16 exterior studies. The only output is the caller's Paint pen commands."""

from math import cos, pi, sin


def _side(p, center, hand):
    """Both sides of the aircraft use distances measured from the centreline."""

    def points(seq):
        return [(center + hand * x, y) for x, y in seq]

    def line(*xy, c="ink", w=2):
        p.line(points(xy), c=c, w=w)

    def poly(*xy, c="ink", w=2, fill=None):
        p.poly(points(xy), c=c, w=w, fill=fill)

    def path(*parts, c="ink", w=2, fill=None):
        terms = []
        for term in parts:
            if isinstance(term, str):
                terms.append(term)
            else:
                x, y = term
                terms.append(f"{center + hand * x} {y}")
        p.path(" ".join(terms), c=c, w=w, fill=fill)

    return line, poly, path


def _cockpit(p):
    # Windshield, one long tandem hood and the shoulder of the dorsal spine.
    p.path(
        "M 9 154 Q 49 150 81 143 C 123 103 165 73 222 51 "
        "C 297 21 396 10 474 16 C 543 21 590 37 624 66 "
        "L 652 95 Q 692 98 734 107",
        w=3,
    )
    p.path("M 13 164 L 83 152 L 637 128 Q 652 120 658 104 L 733 114", c="mid", w=2)
    p.poly([(85, 143), (634, 118), (647, 109), (636, 126), (81, 150)], c=None, fill="light")
    p.path("M 81 143 L 633 119 Q 646 113 652 95", w=3)
    p.path("M 100 136 C 137 102 182 75 222 59 Q 246 84 256 129 Z", w=2)
    p.path(
        "M 237 54 C 312 29 395 19 472 24 C 546 30 588 45 617 71 "
        "L 637 96 L 626 112 L 269 129 Q 260 86 237 54 Z",
        w=2,
    )
    # Glazing highlights follow the crown. Keep the bulk of the glass white.
    p.path("M 150 106 Q 187 79 219 68 L 199 83 Q 176 91 150 106 Z", c=None, fill="blue")
    p.path("M 259 56 Q 324 32 413 30 Q 329 39 273 61 Z", c=None, fill="blue")
    p.path("M 445 31 Q 538 32 591 64 Q 538 44 461 39 Z", c=None, fill="blue")
    # Instrument coamings ahead of each station, then staggered seat backs.
    p.poly(
        [(136, 134), (168, 120), (194, 117), (211, 103), (239, 107), (250, 130)], w=2, fill="mid"
    )
    p.poly([(349, 125), (365, 106), (383, 102), (397, 88), (420, 88), (441, 121)], w=2, fill="mid")
    for x, y, floor in ((297, 69, 127), (488, 49, 118)):
        p.poly(
            [
                (x - 21, floor),
                (x - 10, y + 23),
                (x + 1, y + 12),
                (x + 22, y + 14),
                (x + 20, y + 32),
                (x + 6, floor - 1),
            ],
            fill="light",
        )
        p.poly(
            [
                (x - 7, y + 20),
                (x - 4, y + 3),
                (x + 6, y - 2),
                (x + 31, y + 1),
                (x + 28, y + 22),
                (x + 20, y + 28),
                (x - 3, y + 25),
            ],
            fill="mid",
        )
        p.line([(x + 35, y + 5), (x + 33, y + 28), (x + 15, floor - 2)], w=3)
    p.poly([(529, 116), (554, 85), (575, 81), (602, 91), (615, 112)], c="mid", w=1, fill="light")
    p.line([(9, 195), (76, 188), (97, 184), (579, 162), (606, 155), (733, 146)], w=2)
    p.line([(18, 155), (23, 163), (16, 172), (22, 181), (18, 193)], c="mid", w=1)
    p.line([(728, 107), (723, 118), (730, 125), (723, 140), (729, 147)], c="mid", w=1)


def _canopy_details(p):
    p.path("M 226 54 Q 252 85 262 130", c="mid", w=2)
    p.path("M 407 25 Q 424 42 427 84", w=2)
    p.path("M 413 25 Q 432 45 433 83 L 445 119", c="mid", w=1)
    p.path("M 579 54 Q 608 77 620 109", c="mid", w=2)
    p.line([(207, 101), (200, 88), (218, 86), (226, 103)], c="blue", w=2)
    p.line([(151, 132), (176, 125), (194, 124), (207, 113), (239, 115)], c="paper", w=1)
    p.line([(367, 118), (381, 110), (390, 110), (403, 95), (419, 95)], c="paper", w=1)
    for x, y, floor in ((297, 69, 127), (488, 49, 118)):
        p.line([(x - 3, y + 21), (x + 2, y + 5), (x + 21, y + 7)], c="paper", w=2)
        p.line([(x + 26, y + 3), (x + 22, y + 19), (x + 19, y + 25)], w=2)
        p.line([(x - 14, floor - 4), (x - 4, y + 32), (x + 13, y + 36)], w=2)
        p.line([(x - 6, y + 32), (x + 7, y + 36), (x - 1, floor - 4)], c="mid", w=2)
        p.line(
            [(x - 8, y + 6), (x - 11, y + 1), (x - 8, y - 5), (x + 2, y - 4), (x + 4, y - 1)],
            c="red",
            w=2,
        )
        p.oval(x + 33, y + 29, 3, 3, w=1)
    p.line([(539, 110), (554, 91), (569, 88), (589, 95), (602, 108)], w=2)
    p.line([(568, 90), (576, 111)], c="mid", w=2)
    for x in (286, 298, 365, 377, 459, 471, 549, 561):
        y = round(143 - (x - 81) * 0.044)
        p.line([(x, y + 1), (x + 1, y + 5)], w=1)
    # Lower skin seam, flush covers, and a single red airframe marking.
    p.line([(58, 161), (67, 171), (65, 188), (61, 198)], c="mid", w=1)
    p.line([(111, 151), (124, 158), (125, 180), (116, 198)], c="mid", w=1)
    p.poly([(149, 160), (201, 158), (205, 171), (154, 174)], w=1)
    p.line([(158, 165), (191, 164)], c="mid", w=1)
    p.poly([(281, 152), (313, 151), (298, 173)], c="red", w=2)
    p.poly([(289, 156), (305, 155), (298, 166)], c="red", w=1)
    p.line([(357, 141), (373, 151), (375, 171), (369, 195)], c="mid", w=1)
    p.poly([(449, 144), (519, 141), (523, 155), (451, 159)], w=1)
    p.line([(457, 151), (487, 150)], w=1)
    p.oval(507, 149, 3, 3, c="mid", w=1)
    p.line([(604, 130), (603, 143), (617, 154), (616, 178), (683, 176)], c="mid", w=1)
    p.path("M 356 193 Q 510 182 572 181", c="light", w=2)
    p.line([(663, 114), (671, 127), (715, 125)], c="mid", w=1)


def _inlets(p):
    # The cropped forward fuselage, wing gloves and a gap above each intake lip.
    for hand in (-1, 1):
        line, poly, path = _side(p, 1200, hand)
        path("M", (112, 8), "Q", (161, 27), (248, 28), "L", (358, 34), w=3)
        path("M", (356, 49), "L", (309, 49), "L", (297, 58), "L", (126, 62), "L", (105, 67), w=2)
        poly((120, 52), (304, 47), (295, 61), (121, 66), c=None, fill="mid")
        path(
            "M",
            (118, 61),
            "L",
            (301, 54),
            "L",
            (296, 68),
            "L",
            (281, 181),
            "Q",
            (277, 192),
            (263, 193),
            "L",
            (127, 190),
            "Q",
            (111, 189),
            (109, 174),
            "L",
            (98, 88),
            "Z",
            w=3,
        )
        # Foreshortened, slightly raked rectangular ducts.
        poly((127, 71), (290, 65), (275, 174), (121, 171), (112, 93), c="ink", w=2, fill="light")
        poly((129, 83), (276, 78), (258, 154), (135, 152), (121, 103), c="ink", w=2, fill="mid")
        poly((130, 85), (274, 80), (265, 110), (137, 113), c=None, fill="ink")
        line((126, 73), (139, 98), (265, 95), (285, 67), c="paper", w=2)
        line((120, 171), (136, 152), (256, 154), (275, 174), w=2)
        path("M", (100, 98), "Q", (72, 118), (34, 120), "L", (0, 120), w=2)
    p.path(
        "M 1103 58 Q 1200 126 1297 58 Q 1276 106 1200 107 Q 1124 106 1103 58 Z",
        c=None,
        fill="light",
    )
    p.path("M 1075 8 C 1087 55 1129 93 1200 95 C 1271 93 1313 55 1325 8", w=3)
    p.poly([(1180, 121), (1188, 128), (1212, 128), (1220, 121)], w=2, fill="light")


def _inlet_details(p):
    for hand in (-1, 1):
        line, poly, path = _side(p, 1200, hand)
        line((109, 14), (89, 42), (58, 61), (30, 67), (0, 69), c="mid", w=1)
        line((105, 41), (129, 43), (154, 34), (353, 40), c="mid", w=1)
        line((116, 17), (147, 35), (164, 36), w=1)
        line((320, 33), (313, 46), (330, 46), (336, 34), w=1)
        line((63, 99), (79, 95), (96, 81), (101, 62), w=1)
        line((15, 109), (42, 110), (56, 107), c="mid", w=1)
        line((123, 68), (283, 62), w=1)
        line((300, 63), (311, 72), (296, 157), (281, 182), w=2)
        line((112, 129), (119, 178), (269, 181), (279, 176), c="mid", w=1)
        line((131, 111), (136, 117), (263, 114), (269, 108), w=1)
        # Perspective seams and ramp shadow, not a visible turbine face.
        for i in range(5):
            line((134 + i, 121 + 6 * i), (261 - i, 119 + 6 * i), c="light", w=1)
        line((114, 95), (139, 116), (148, 150), w=2)
        line((279, 81), (261, 115), (246, 151), w=2)
        line((146, 161), (250, 163), (266, 171), c="mid", w=1)
        for j in (0, 1, 2):
            line((292 - 2 * j, 112 + 11 * j), (300 - 2 * j, 109 + 11 * j), c="mid", w=1)
        # Dark serrations below the lip, interrupted ahead of each joint.
        for a, b in ((135, 157), (170, 202), (215, 243), (256, 273)):
            y = 185 + round((a - 132) * 0.016)
            line((a, y), (b, y), c="mid", w=1)
    p.path("M 1153 83 Q 1200 96 1247 83", w=1)
    p.line([(1200, 72), (1200, 89)], c="mid", w=1)
    p.line([(1187, 121), (1193, 125), (1207, 125), (1213, 121)], w=1)


def _exhausts(p):
    for hand in (-1, 1):
        line, poly, path = _side(p, 2028, hand)
        # Tailplane roots taper away on either side of the nacelles.
        line((218, 68), (248, 53), (265, 55), (358, 84), w=3)
        line((360, 94), (261, 85), (240, 101), w=2)
        poly((229, 94), (245, 73), (259, 71), (355, 91), (257, 84), c=None, fill="light")
        line((246, 55), (261, 12), (267, 11), (268, 55), w=2)
        line((233, 131), (254, 154), (264, 188), (254, 186), (223, 159), w=2)
        path("M", (93, 38), "Q", (65, 47), (36, 44), "L", (18, 40), w=3)
        path("M", (87, 156), "Q", (63, 139), (30, 135), "L", (0, 135), w=2)
        poly((57, 116), (77, 110), (86, 149), (36, 130), (0, 127), (0, 116), c=None, fill="light")
        x = 2028 + hand * 153
        p.oval(x, 106, 92, 91, w=3)
        p.oval(x, 106, 86, 85, w=2)
        p.oval(x, 106, 71, 70, w=3)
        p.oval(x, 106, 65, 64, w=2, fill="mid")
        p.oval(x, 106, 45, 44, w=2, fill="ink")
    # Foreshortened centre stinger and the smaller end cap, above the nozzles.
    p.path(
        "M 1985 65 Q 1987 19 2028 18 Q 2069 19 2071 65 "
        "L 2065 97 Q 2058 119 2028 120 Q 1998 119 1991 97 Z",
        w=3,
    )
    p.path(
        "M 1991 82 Q 2028 127 2065 82 Q 2060 118 2028 118 Q 1996 116 1991 82 Z",
        c=None,
        fill="light",
    )
    p.oval(2028, 60, 28, 27, w=2)
    p.oval(2028, 60, 20, 20, c="mid", w=2)


def _nozzle_detail(p, x):
    def radial(r, a):
        return round(x + r * cos(a)), round(106 + (r - 1) * sin(a))

    # Alternating overlapping outer petals with a visible recess at the lip.
    pitch = 2 * pi / 18
    for i in range(18):
        a = i * pitch
        p.line([radial(86, a), radial(76, a + 0.018), radial(71, a + 0.073)], w=2)
        p.line(
            [
                radial(82, a + 0.052),
                radial(76, a + 0.079),
                radial(74, a + 0.14),
                radial(74, a + pitch - 0.06),
            ],
            c="mid",
            w=1,
        )
        p.line([radial(89, a + 0.05), radial(89, a + 0.19)], c="mid", w=1)
        p.line([radial(64, a), radial(48, a + 0.048)], w=1)
    p.oval(x, 106, 57, 56, c="light", w=1)
    p.oval(x, 106, 49, 48, c="ink", w=2)
    # Thin concentric hoops and radial bars visible inside the dark opening.
    for r in (38, 28, 16):
        p.oval(x, 106, r, r - 1, c="light", w=1)
    for i in range(9):
        a = i * 2 * pi / 9 + 0.17
        p.line([radial(14, a), radial(42, a)], c="mid", w=2)
    p.oval(x, 106, 9, 9, c="mid", w=2)


def _exhaust_details(p):
    for hand in (-1, 1):
        line, poly, path = _side(p, 2028, hand)
        _nozzle_detail(p, 2028 + hand * 153)
        line((242, 70), (260, 60), (340, 83), c="mid", w=1)
        line((251, 78), (259, 68), (279, 73), (277, 83), w=1)
        line((257, 52), (264, 17), c="mid", w=1)
        line((239, 148), (257, 180), (230, 159), c="mid", w=1)
        line((46, 56), (59, 55), (78, 48), w=1)
        line((44, 72), (63, 69), c="mid", w=2)
        line((43, 90), (56, 92), (60, 105), w=1)
        line((30, 119), (52, 119), (77, 139), c="mid", w=1)
    p.path("M 1994 44 Q 2028 18 2062 44", c="mid", w=1)
    p.path("M 1996 88 Q 2028 115 2060 88", w=1)
    p.line([(2028, 89), (2028, 107)], c="mid", w=1)
    p.oval(2028, 60, 13, 13, w=2)
    p.line([(2016, 60), (2040, 60)], w=1)
    p.line([(2019, 63), (2037, 63)], c="mid", w=1)
    p.rect(2023, 24, 2033, 29, c="red", w=1, fill="red")


def stage1(p):
    _cockpit(p)
    _inlets(p)
    _exhausts(p)


def stage2(p):
    _canopy_details(p)
    _inlet_details(p)
    _exhaust_details(p)
