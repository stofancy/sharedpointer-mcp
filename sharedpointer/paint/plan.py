"""01. Original J-16 plan view, nose left. Local coordinates are 1280 by 840.

The half-span coordinate is measured from the fuselage centre. This is a
visual recognition drawing, not a dimensioned engineering plan.
"""

from math import cos, pi, sin


class Half:
    """Apply the same wing geometry above and below the drawing centreline."""

    def __init__(self, p, sign):
        self.p = p
        self.sign = sign

    def y(self, d):
        return 420 + self.sign * d

    def curve(self, data, c="ink", w=2, fill=None):
        seq = []
        j = 0
        for s in data.split():
            if s in ("M", "L", "Q", "C", "Z"):
                seq.append(s)
            else:
                seq.append(s if not j % 2 else str(self.y(int(s))))
                j += 1
        self.p.path(" ".join(seq), c=c, w=w, fill=fill)

    def ln(self, *xy, c="ink", w=1):
        self.p.line([(x, self.y(y)) for x, y in xy], c=c, w=w)

    def panel(self, xy, c="ink", w=1, fill=None):
        self.p.poly([(x, self.y(y)) for x, y in xy], c=c, w=w, fill=fill)

    def box(self, x1, y1, x2, y2, c="ink", w=1, fill=None):
        ya, yb = sorted((self.y(y1), self.y(y2)))
        self.p.rect(x1, ya, x2, yb, c=c, w=w, fill=fill)

    def oval(self, x, y, rx, ry, c="ink", w=1, fill=None):
        self.p.oval(x, self.y(y), rx, ry, c=c, w=w, fill=fill)


def _base(s):
    # Narrow bands of tone let the white paper stand in for the aluminium skin.
    s.curve("M 18 1 Q 99 29 169 26 L 171 33 Q 105 32 18 1 Z", None, 1, "light")
    s.curve(
        "M 210 33 Q 253 34 282 43 C 357 65 412 90 470 100 L 487 109 Q 376 89 308 56 Q 266 40 210 33 Z",
        None,
        1,
        "light",
    )
    s.panel([(507, 118), (807, 402), (816, 402), (536, 128)], None, fill="light")
    s.panel([(914, 402), (926, 138), (916, 138), (905, 402)], None, fill="light")
    s.panel([(936, 135), (1083, 255), (1094, 255), (948, 135)], None, fill="light")
    s.panel([(1116, 255), (1199, 127), (1181, 127), (1108, 255)], None, fill="light")
    # Inboard shoulders, engines, nozzle petals and the fairing between them.
    s.curve(
        "M 528 64 C 651 76 795 92 973 90 L 1088 88 L 1088 72 Q 862 81 528 64 Z", None, 1, "light"
    )
    s.curve(
        "M 672 33 Q 835 16 964 19 L 1088 21 L 1088 31 L 936 30 Q 748 31 672 33 Z", None, 1, "light"
    )
    s.panel([(976, 19), (1088, 22), (1088, 88), (976, 91)], None, fill="light")
    s.panel([(1059, 22), (1088, 23), (1088, 88), (1059, 89)], None, fill="mid")
    s.panel([(1088, 22), (1164, 26), (1164, 84), (1088, 88)], None, fill="mid")
    s.panel([(1089, 35), (1163, 40), (1163, 59), (1089, 59)], None, fill="light")
    s.curve(
        "M 770 103 Q 823 125 930 123 L 1112 114 L 1137 107 L 937 114 Q 836 116 770 103 Z",
        None,
        1,
        "light",
    )
    s.curve("M 826 99 Q 965 95 1101 106 L 1114 111 L 938 105 Q 857 104 826 99 Z", None, 1, "mid")
    s.curve(
        "M 894 11 Q 1012 9 1089 16 L 1192 11 L 1225 8 Q 1133 7 1054 9 L 894 11 Z", None, 1, "light"
    )
    # Flight configuration, swept wings, cut tips and unstowed empty rails.
    s.curve(
        "M 14 0 C 32 8 99 31 171 33 C 209 35 238 31 267 39 C 313 50 371 76 444 93 Q 481 102 508 119 L 807 402 L 914 402 L 927 135 L 936 135 L 1083 255 L 1117 255 L 1200 128 L 1201 112 L 1145 108 L 1118 103 L 1088 100 L 1088 88 L 1164 84 L 1164 26 L 1089 21 L 1098 15 Q 1160 15 1199 11 L 1249 7 L 1265 3 L 1266 0",
        w=3,
    )
    s.panel(
        [(776, 404), (799, 401), (915, 401), (928, 405), (926, 410), (793, 410), (776, 407)],
        w=2,
        fill="light",
    )
    s.ln((807, 402), (508, 119), w=2)
    # The dorsal fairing is wider than the canopy at its rear.
    s.curve(
        "M 173 33 Q 286 28 385 36 C 447 40 509 58 574 53 C 666 42 725 21 820 19 Q 962 15 1089 21",
        w=2,
    )
    s.curve("M 267 39 Q 382 65 455 71 Q 677 70 883 88 Q 1013 95 1088 88", w=2)
    s.curve("M 738 96 Q 801 124 893 124 L 1070 119 Q 1114 117 1145 108", w=2)
    s.curve("M 744 96 C 828 93 991 90 1118 103", w=2)
    s.curve("M 768 98 Q 841 113 943 111 L 1096 111 L 1124 107 L 1097 103 Q 925 94 768 98 Z", w=2)
    s.ln((1088, 22), (1088, 88), w=2)
    s.ln((1058, 20), (1058, 89), w=2)
    s.curve("M 968 18 Q 979 52 968 91", w=2)
    s.curve("M 859 15 L 987 14 Q 1031 14 1098 15", w=1)
    # Control surfaces.
    s.ln((509, 120), (566, 129), (834, 401), w=2)
    s.ln((911, 400), (875, 400), (842, 151), (845, 139), (926, 139), w=2)
    s.ln((848, 201), (922, 202), w=2)
    s.ln((860, 289), (919, 288), w=2)
    s.ln((952, 138), (1008, 146), (1100, 253), w=1)
    s.ln((1200, 126), (1102, 129), (1046, 129), (1006, 145), w=1)


def stage1(p):
    """Lay down a recognisable airframe before any fine surface work."""
    for sign in (-1, 1):
        _base(Half(p, sign))
    p.path("M 167 387 Q 179 420 167 453", c="ink", w=2)
    p.path(
        "M 455 391 Q 478 386 517 389 L 652 401 L 669 408 L 669 432 L 652 439 L 517 451 Q 478 454 455 449 L 463 431 L 463 409 Z",
        c="ink",
        w=2,
    )
    p.path(
        "M 207 420 C 210 405 236 396 278 395 C 338 392 410 396 432 420 C 410 444 338 448 278 445 C 236 444 210 435 207 420 Z",
        c="ink",
        w=3,
        fill="light",
    )
    p.path("M 218 420 Q 230 404 260 402 L 260 438 Q 230 436 218 420 Z", c="ink", w=2, fill="mid")
    p.path("M 265 401 Q 301 397 334 400 L 334 440 Q 301 443 265 439 Z", c="ink", w=2)
    p.path("M 342 400 Q 400 400 419 420 Q 400 440 342 440 Z", c="ink", w=2)
    p.oval(216, 401, 10, 9, c="ink", w=2, fill="mid")


def _wing(s):
    # Butt lines, inspection panels and hinges. Spanwise runs stop at the crest.
    s.ln((484, 109), (551, 115), (651, 126), (781, 128), (843, 133), (925, 133), c="mid")
    s.ln((542, 127), (609, 128), (646, 158), (842, 158), c="mid")
    s.ln((623, 188), (687, 190), (761, 188), (847, 188), c="light")
    s.ln((676, 240), (745, 239), (853, 239), c="mid")
    s.ln((761, 325), (835, 325), (866, 327), c="mid")
    s.ln((811, 378), (870, 378), c="mid")
    s.ln((569, 131), (722, 135), (802, 140), (842, 151), c="mid")
    s.ln((589, 153), (634, 165), (728, 249), (810, 337), (853, 395), c="mid")
    s.ln((654, 130), (695, 164), (773, 240), (809, 259), c="light")
    s.ln((707, 130), (741, 171), (771, 197), (828, 197), (846, 183), c="mid")
    s.ln((799, 134), (807, 171), (839, 174), (841, 184), c="mid")
    s.ln((749, 242), (803, 308), (850, 377), (868, 377), c="light")
    s.ln((835, 199), (849, 302), (861, 377), c="mid")
    for lead, station, inner in [
        (571, 179, 611),
        (657, 260, 692),
        (736, 335, 768),
        (778, 375, 808),
    ]:
        s.ln((lead, station), (inner, station - 5), w=1)
    for x, y in [(584, 183), (668, 262), (746, 337)]:
        s.ln((x, y), (x + 17, y + 16), c="mid", w=2)
    s.panel([(846, 144), (853, 151), (886, 389), (878, 393)], c="mid")
    for x, y in [(848, 157), (855, 205), (863, 265), (873, 343), (879, 383)]:
        s.panel(
            [(x - 5, y), (x + 16, y), (x + 23, y + 3), (x + 16, y + 5), (x - 4, y + 4)],
            c="ink",
            fill="light",
        )
    for x, y in [(700, 177), (746, 218), (778, 245), (829, 347)]:
        s.oval(x, y, 5, 5, c="mid")
    s.panel([(660, 139), (679, 140), (686, 147), (668, 146)], c="mid")
    s.panel([(767, 150), (785, 150), (788, 164), (781, 166), (767, 165)], c="mid")
    s.panel([(795, 209), (827, 209), (830, 231), (802, 230)], c="mid")
    s.ln((794, 405), (912, 405), (921, 408), c="mid")
    for x in (809, 837, 886, 907):
        s.ln((x, 401), (x, 410), w=1)
    s.ln((788, 406), (796, 406), c="ink", w=2)
    # Recognition marking. Its forward point always faces the aircraft nose.
    for d in (-1, 1):
        s.panel(
            [(804, 284 + d * 10), (804, 284 + d * 35), (815, 284 + d * 32), (815, 284 + d * 10)],
            None,
            fill="red",
        )
        s.ln((808, 284 + d * 14), (808, 284 + d * 32), c="paper", w=2)
    star = [
        (
            809 + round((17 if not k % 2 else 7.5) * cos(pi + k * pi / 5)),
            284 + round((17 if not k % 2 else 7.5) * sin(pi + k * pi / 5)),
        )
        for k in range(10)
    ]
    s.panel(star, c="red", w=2, fill="red")


def _engine(s):
    s.curve("M 514 62 C 594 62 671 53 730 43 C 815 32 936 33 971 36", c="mid", w=1)
    s.curve("M 562 70 Q 622 61 765 60 L 970 63", c="light", w=1)
    s.curve("M 638 43 Q 699 31 758 29 Q 874 22 950 25", c="light", w=1)
    s.curve("M 537 54 Q 547 62 552 72 L 549 115", c="mid", w=1)
    s.curve("M 643 43 Q 653 57 652 75 L 647 88 L 653 124", c="mid", w=1)
    for x, y, a in [(729, 31, 81), (786, 22, 83), (865, 18, 87), (936, 18, 90)]:
        s.curve(f"M {x} {y} Q {x + 13} 51 {x} {a}", c="mid", w=1)
    s.curve("M 732 81 Q 741 93 724 127", c="mid", w=1)
    s.panel([(661, 89), (683, 81), (715, 83), (722, 91), (709, 107), (663, 104)], c="mid")
    s.ln((679, 85), (681, 103), c="mid")
    s.box(787, 46, 816, 57, c="mid")
    s.box(882, 42, 928, 55, c="mid")
    s.ln((887, 49), (897, 49), c="mid")
    s.oval(823, 76, 6, 4, c="mid")
    for x in (912, 926, 940):
        s.ln((x, 68), (x, 79), c="mid")
    for x in (981, 1018, 1043):
        s.ln((x, 21), (x, 90), c="ink")
    for i, y in enumerate((26, 34, 43, 52, 61, 70, 79, 85)):
        s.ln((973, y), (1017, y + 1), (1056, y + 1), (1086, y + 1), c="mid" if i % 3 else "ink")
    s.ln((985, 28), (1056, 28), c="paper", w=2)
    s.ln((987, 45), (1042, 45), c="paper", w=4)
    s.ln((988, 77), (1057, 77), c="mid", w=3)
    for x in (1066, 1078):
        s.ln((x, 22), (x, 88), c="ink")
    s.ln((1094, 23), (1094, 88), c="ink", w=2)
    s.ln((1108, 23), (1108, 87), c="ink")
    s.ln((1158, 26), (1158, 85), c="ink", w=2)
    for i in range(8):
        a, b = 25 + round(i * 8.7), 28 + round(i * 7.6)
        s.ln((1095, a), (1108, a), (1124, b + 2), (1158, b), c="ink", w=1)
        if i in (1, 2, 3, 5):
            s.ln((1113, a + 3), (1152, b + 4), c="paper", w=1)
    # Two slim fin roots, tapering in plan, and the all-moving tailplanes.
    s.curve("M 825 102 Q 958 115 1103 107", w=1)
    for x in (874, 929, 987, 1041, 1082):
        s.ln((x, 100), (x + 3, 111), c="ink")
    s.ln((940, 116), (1045, 114), (1099, 112), c="mid")
    s.ln((938, 135), (1017, 135), (1112, 135), (1185, 137), w=1)
    s.ln((955, 151), (1010, 153), (1078, 224), (1134, 224), c="mid")
    s.ln((1016, 202), (1070, 202), (1110, 252), c="mid")
    s.ln((1047, 145), (1147, 145), (1161, 156), (1113, 231), (1090, 232), c="mid")
    s.ln((1132, 136), (1067, 196), c="light")
    s.ln((974, 165), (1004, 165), c="mid")
    s.oval(990, 144, 6, 4, c="mid")
    s.oval(1091, 181, 5, 5, c="mid")


def _forward(s):
    s.curve("M 51 10 Q 111 22 169 21", c="light", w=1)
    s.ln((183, 33), (184, 19), (181, 5), (180, 0), c="mid")
    s.curve("M 210 21 C 275 36 358 29 432 23 Q 454 18 463 6", c="mid", w=1)
    s.ln((267, 39), (274, 32), (278, 26), c="mid")
    s.ln((332, 60), (340, 35), (341, 27), c="mid")
    s.ln((377, 32), (382, 48), (385, 64), (416, 86), c="mid")
    s.curve("M 410 38 Q 431 54 424 68 L 423 88", c="mid", w=1)
    s.ln((454, 42), (470, 60), (463, 71), (462, 97), w=1)
    s.ln((480, 49), (495, 64), (490, 72), (487, 106), c="mid")
    s.ln((393, 75), (430, 83), (477, 91), (531, 101), (635, 103), c="mid")
    s.panel([(494, 75), (539, 76), (539, 96), (493, 86)], c="mid")
    s.curve("M 564 81 Q 588 72 626 83 L 624 101 L 574 98 Z", c="mid", w=1)
    s.ln((578, 113), (641, 117), (712, 118), (770, 113), c="light")
    s.ln((337, 49), (400, 68), (456, 81), c="mid")
    s.ln((438, 85), (449, 88), c="ink", w=2)
    s.oval(525, 84, 5, 4, c="mid")
    for x in range(510, 594, 14):
        s.ln((x, 59), (x + 4, 62), c="mid")
    s.curve("M 485 24 Q 497 27 520 26 L 642 15", c="mid", w=1)
    s.ln((570, 34), (574, 41), (591, 37), (589, 32), c="mid")
    s.ln((659, 18), (659, 11), (664, 10), c="ink")


def _tandem(p):
    # The windscreen is separate from the two seats under the long canopy.
    p.path("M 222 419 Q 235 407 255 406 L 255 414 L 225 423 Z", c=None, fill="blue")
    p.line([(229, 419), (248, 410), (255, 410)], c="paper", w=2)
    for x in (267, 343):
        p.poly([(x + 3, 404), (x + 42, 404), (x + 29, 411), (x + 4, 413)], c=None, fill="blue")
        p.poly([(x + 8, 435), (x + 42, 427), (x + 43, 435)], c=None, fill="mid")
        p.line([(x + 9, 412), (x + 26, 406), (x + 38, 406)], c="paper", w=2)
        p.line([(x + 11, 413), (x + 11, 427), (x + 18, 431)], c="ink", w=2)
        p.poly(
            [
                (x + 17, 420),
                (x + 23, 411),
                (x + 38, 408),
                (x + 48, 412),
                (x + 48, 428),
                (x + 38, 432),
                (x + 23, 429),
            ],
            w=1,
            fill="mid",
        )
        p.rect(x + 37, 410, x + 47, 430, c="ink", w=2, fill="ink")
        p.oval(x + 30, 420, 8, 7, c="ink", w=1, fill="paper")
        p.line([(x + 26, 415), (x + 25, 420), (x + 26, 425)], c="mid", w=2)
        p.line([(x + 40, 414), (x + 40, 426)], c="light", w=2)
    p.line([(324, 401), (319, 408), (319, 432), (324, 439)], c="ink", w=2)
    p.line([(338, 401), (338, 439)], c="ink", w=3)
    p.line([(404, 412), (401, 418), (401, 424), (405, 428)], c="ink", w=2)
    p.oval(214, 399, 4, 4, c="ink", w=1, fill="blue")
    p.rect(197, 433, 224, 442, c="mid", w=1)
    p.line([(196, 435), (192, 439), (195, 449), (222, 449)], c="mid", w=1)
    p.poly([(354, 448), (366, 448), (360, 455)], c="red", w=1)
    p.line([(307, 450), (317, 450)], c="mid", w=1)
    p.line([(226, 420), (258, 420)], c="ink", w=1)


def stage2(p):
    """Finish panel lines and registration marks, then connect three detail views."""
    for sign in (-1, 1):
        s = Half(p, sign)
        _forward(s)
        _wing(s)
        _engine(s)
    p.line([(668, 420), (735, 420), (757, 415), (821, 415), (848, 420), (1033, 420)], c="mid", w=1)
    p.line([(733, 420), (758, 425), (822, 425), (848, 420)], c="mid", w=1)
    p.rect(777, 417, 809, 423, c="mid", w=1)
    p.rect(948, 412, 985, 428, c="mid", w=1)
    p.line([(1048, 420), (1249, 420)], c="mid", w=1)
    for x, half in [
        (684, 21),
        (860, 15),
        (923, 14),
        (1002, 14),
        (1052, 14),
        (1083, 14),
        (1117, 14),
        (1177, 12),
        (1212, 10),
        (1245, 7),
    ]:
        p.line([(x, 420 - half), (x, 420 + half)], c="ink" if x >= 1052 else "mid", w=1)
    p.line([(1130, 414), (1172, 414)], c="light", w=2)
    p.line([(1185, 425), (1211, 425)], c="mid", w=2)
    p.line([(442, 420), (475, 420)], c="mid", w=1)
    p.rect(477, 410, 491, 430, c="mid", w=1)
    _tandem(p)
    for pts in (
        [(169, 182), (235, 182), (304, 403)],
        [(169, 658), (339, 658), (462, 500)],
        [(1232, 637), (1232, 474), (1140, 474)],
    ):
        p.line(pts, c="blue", w=2)
        x, y = pts[-1]
        p.oval(x, y, 5, 5, c="blue", w=1, fill="blue")
