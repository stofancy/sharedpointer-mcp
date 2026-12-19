"""J-16, dorsal view. Coordinates are stations from the left and half-spans.

The upper half is starboard. Use the same planform on both sides, with a
separate highlight and shadow pass so the illumination comes from above.
"""

from math import cos, pi, sin


class Side:
    def __init__(self, p, sign):
        self.p, self.sign = p, sign

    def y(self, r):
        return 440 + self.sign * r

    def line(self, *pts, c="ink", w=1):
        self.p.line([(x, self.y(r)) for x, r in pts], c, w)

    def panel(self, *pts, c="ink", w=1, fill=None):
        self.p.poly([(x, self.y(r)) for x, r in pts], c, w, fill)

    def wash(self, color, *pts):
        self.panel(*pts, c=None, fill=color)

    def curve(self, d, c="ink", w=1, fill=None):
        tokens = d.split()
        i = 0
        for j, t in enumerate(tokens):
            if t.isalpha():
                continue
            if i % 2:
                tokens[j] = str(self.y(int(t)))
            i += 1
        self.p.path(" ".join(tokens), c, w, fill)

    def oval(self, x, r, a, b, c="ink", w=1, fill=None):
        self.p.oval(x, self.y(r), a, b, c, w, fill)


def _skin(s):
    # Pale metal around the wing box, flaperons and stabilators.
    s.curve(
        "M 277 34 C 374 49 457 84 557 88 L 702 98 L 840 98 Q 694 111 593 105 Q 426 74 277 34 Z",
        None,
        fill="light",
    )
    s.wash("light", (559, 121), (889, 417), (920, 417), (630, 140))
    s.wash("light", (932, 146), (962, 418), (1009, 418), (1023, 143))
    s.wash("light", (772, 136), (893, 245), (927, 271), (944, 269), (935, 162), (906, 148))
    s.wash("light", (1034, 137), (1195, 265), (1214, 265), (1116, 158))
    s.wash("light", (1215, 265), (1231, 265), (1324, 132), (1299, 135))
    s.wash("light", (1088, 143), (1130, 156), (1286, 154), (1302, 136))
    s.wash(
        "light",
        (849, 422),
        (878, 417),
        (1010, 417),
        (1026, 421),
        (1023, 426),
        (870, 426),
        (849, 424),
    )
    # Engine spines, the dorsal fairing and parallel fin roots.
    s.curve(
        "M 402 38 C 513 41 568 69 708 39 Q 838 9 1075 19 "
        "L 1075 29 Q 871 23 731 49 C 576 75 529 55 402 38 Z",
        None,
        fill="light",
    )
    s.curve(
        "M 512 69 C 735 65 877 65 1074 71 L 1203 72 L 1203 91 Q 1032 101 901 87 L 738 80 Z",
        None,
        fill="light",
    )
    s.curve(
        "M 798 100 Q 875 128 968 128 L 1180 123 L 1262 109 L 1059 112 Q 940 119 798 100 Z",
        None,
        fill="light",
    )
    s.curve("M 857 11 L 1071 9 L 1327 6 L 1209 16 L 1047 16 Z", None, fill="light")
    s.wash("light", (1071, 19), (1203, 22), (1203, 91), (1071, 94))
    s.wash("light", (1203, 22), (1288, 27), (1288, 86), (1203, 91))
    # Darker faces around the exhausts and at the control surface gaps.
    s.wash("mid", (1168, 21), (1203, 22), (1203, 91), (1168, 92))
    s.wash("mid", (1077, 80), (1168, 78), (1168, 91), (1073, 94))
    s.wash("mid", (1204, 23), (1288, 27), (1288, 37), (1204, 34))
    s.wash("mid", (1203, 58), (1288, 58), (1288, 86), (1203, 91))
    s.wash("mid", (1279, 27), (1288, 27), (1288, 86), (1279, 86))
    s.wash("mid", (933, 148), (962, 417), (970, 417), (944, 154))
    s.wash("mid", (1324, 131), (1324, 117), (1272, 111), (1245, 119), (1222, 131))
    s.curve(
        "M 827 101 Q 913 89 1148 99 L 1235 107 L 1227 114 Q 1035 99 827 101 Z", None, fill="mid"
    )
    # Cool shadows, held back from the large white upper wing panels.
    s.wash("steel", (566, 127), (889, 417), (899, 417), (602, 147))
    s.wash("steel", (1003, 413), (1009, 417), (1023, 144), (1014, 146))
    s.wash("steel", (1040, 141), (1195, 265), (1203, 265), (1078, 165))
    s.wash("steel", (1231, 264), (1324, 131), (1310, 134), (1223, 264))
    s.wash("steel", (1204, 70), (1279, 69), (1279, 78), (1204, 82))
    s.wash("steel", (1081, 71), (1167, 69), (1167, 76), (1080, 79))
    s.curve(
        "M 795 100 Q 923 126 1048 119 L 1211 116 L 1120 125 L 982 127 Q 861 126 795 100 Z",
        None,
        fill="steel",
    )
    s.curve("M 570 72 C 808 75 963 87 1076 85 L 1072 94 Q 954 94 842 82 Z", None, fill="steel")
    s.curve("M 332 48 Q 448 82 562 104 L 690 115 Q 587 118 473 89 Z", None, fill="steel")
    # Glints on the lips and the narrow crown of the nacelles.
    s.curve("M 648 55 Q 886 29 1068 37 L 1067 41 Q 899 38 648 55 Z", None, fill="ice")
    s.line((1079, 40), (1166, 40), c="paper", w=5)
    s.line((1205, 43), (1278, 46), c="paper", w=3)
    s.line((946, 157), (972, 413), c="paper", w=2)
    s.line((881, 420), (1006, 420), c="paper", w=2)
    s.line((1091, 147), (1291, 145), c="paper", w=2)
    s.line((889, 115), (1035, 118), (1182, 115), c="paper", w=2)


def _edges(s):
    # One continuous, unbroken silhouette from the radome to the tail sting.
    s.curve(
        "M 19 0 C 25 7 104 32 185 34 C 236 36 260 31 299 41 "
        "C 392 65 426 82 488 95 Q 533 106 559 121 L 889 417 "
        "L 1009 417 L 1023 137 L 1034 137 L 1195 265 L 1231 265 "
        "L 1324 132 L 1324 116 L 1262 110 L 1232 105 L 1203 103 "
        "L 1203 91 L 1288 86 L 1288 27 L 1203 22 L 1212 16 "
        "Q 1306 14 1371 8 L 1390 4 Q 1395 3 1395 0",
        w=3,
    )
    s.panel(
        (849, 422), (878, 417), (1010, 417), (1026, 421), (1023, 426), (870, 426), (849, 424), w=2
    )
    s.curve(
        "M 185 34 Q 312 29 407 37 C 502 41 544 66 652 50 C 795 30 820 10 1071 19 L 1203 22", w=2
    )
    s.curve("M 298 41 C 416 70 471 70 560 72 C 816 77 934 101 1203 91", w=2)
    s.curve("M 801 99 Q 877 128 982 128 L 1177 123 Q 1210 122 1262 110", w=2)
    s.curve("M 816 99 Q 1011 85 1203 103", w=2)
    s.curve(
        "M 836 101 Q 938 95 1107 102 L 1214 106 L 1245 110 "
        "L 1220 114 L 1030 115 Q 911 114 836 101 Z",
        w=2,
    )
    s.curve("M 1071 19 Q 1086 56 1071 94", w=2)
    s.line((1168, 21), (1168, 92), w=2)
    s.line((1203, 22), (1203, 91), w=2)
    s.line((946, 15), (1066, 14), (1212, 16))
    s.line((559, 121), (630, 140), (920, 417), w=2)
    s.line((1023, 143), (937, 143), (932, 148), (962, 417), w=2)
    s.line((939, 208), (1019, 208), w=2)
    s.line((949, 302), (1015, 302), w=2)
    s.line((1034, 137), (1116, 158), (1214, 265))
    s.line((1096, 153), (1148, 134), (1324, 132))
    s.line((1224, 128), (1262, 110))


def _wing_structure(s):
    # Lines are stopped manually at the hinges, slats and fin fairings.
    s.line((521, 105), (609, 119), (754, 131), (919, 134), (1023, 133), c="mid")
    s.line((600, 132), (774, 136), (885, 141), (932, 148), c="mid")
    s.line((631, 140), (690, 144), (714, 169), (934, 169), c="mid")
    s.line((693, 200), (761, 200), (817, 198), (938, 198), c="light")
    s.line((742, 247), (817, 246), (942, 246), c="mid")
    s.line((801, 303), (867, 303), (949, 304), c="light")
    s.line((839, 340), (902, 340), (953, 340), c="mid")
    s.line((889, 388), (958, 388), c="mid")
    s.line((653, 162), (698, 170), (819, 284), (894, 362), (940, 417), c="mid")
    s.line((722, 135), (800, 212), (846, 246), c="light")
    s.line((778, 138), (860, 212), (916, 211), (938, 198), c="mid")
    s.line((872, 141), (889, 181), (927, 183), (934, 190), c="mid")
    s.line((837, 311), (887, 352), (925, 388), (954, 388), c="light")
    s.line((914, 211), (937, 350), (945, 388), c="mid")
    s.line((945, 150), (973, 410), (967, 417), c="mid")
    s.line((1064, 161), (1119, 163), (1194, 236), (1251, 236), c="mid")
    s.line((1118, 204), (1177, 204), (1222, 264), c="mid")
    s.line((1167, 149), (1265, 148), (1281, 159), (1230, 238), (1197, 239), c="mid")
    s.line((1245, 137), (1175, 204), c="light")
    s.line((1173, 155), (1199, 180), (1270, 180), c="light")
    s.line((1088, 180), (1135, 180), c="mid")
    # Slat breaks and the wingtip launcher.
    for r in (183, 268, 347, 392):
        x = 559 + round((r - 121) * 330 / 296)
        a = 630 + round((r - 145) * 290 / 277)
        s.line((x, r), (a, r - 5))
        s.line((x + 8, r + 3), (x + 22, r + 15), c="mid", w=2)
    s.line((870, 423), (1012, 423), (1020, 425), c="mid")
    for x in (889, 916, 971, 1003):
        s.line((x, 418), (x, 426))
    s.line((862, 422), (875, 422), w=2)


def _shell(p):
    # The dielectric nose has a blunt, uninterrupted point. The canopy and
    # its two cockpits share the same narrow sill.
    p.path(
        "M 20 440 C 30 430 110 407 185 406 Q 199 440 185 474 C 110 473 30 450 20 440 Z",
        None,
        fill="light",
    )
    p.path("M 25 443 Q 108 464 190 457 L 185 474 Q 100 472 25 443 Z", None, fill="steel")
    p.path("M 56 430 Q 135 409 183 410 L 186 416 Q 128 414 56 430 Z", None, fill="paper")
    p.path("M 232 468 Q 332 477 409 461 L 474 450 Q 450 478 292 473 Z", None, fill="light")
    p.path(
        "M 499 409 Q 526 403 571 407 L 718 420 L 742 430 L 742 450 "
        "L 718 460 L 571 473 Q 526 477 499 471 L 510 451 L 510 429 Z",
        "ink",
        2,
        "light",
    )
    p.path(
        "M 504 412 Q 548 405 601 413 L 719 424 L 734 432 L 734 443 L 567 458 L 510 456 L 514 431 Z",
        None,
        fill="paper",
    )
    p.path("M 510 463 L 642 458 L 733 448 L 714 456 L 571 469 L 506 468 Z", None, fill="steel")
    p.path(
        "M 228 440 C 236 417 285 414 317 413 C 405 411 457 420 474 440 "
        "C 457 460 405 469 317 467 C 285 466 236 463 228 440 Z",
        "ink",
        3,
        "steel",
    )
    p.path("M 237 440 Q 251 422 287 421 L 287 459 Q 251 458 237 440 Z", "ink", 2, "ice")
    p.path("M 294 420 Q 341 416 372 419 L 372 461 Q 341 464 294 460 Z", "ink", 2, "ice")
    p.path("M 380 420 Q 434 421 461 440 Q 434 459 380 460 Z", "ink", 2, "ice")
    p.oval(238, 420, 11, 10, "ink", 2, "mid")


def _longerons(s):
    # Fine seams converge along the wing-root extensions.
    s.curve("M 73 9 Q 126 18 189 19", "mid")
    s.line((198, 33), (203, 16), (201, 0), c="mid")
    s.curve("M 228 22 Q 312 39 434 27 Q 480 23 510 8", "mid")
    s.line((294, 26), (291, 33), (292, 39), c="mid")
    s.line((376, 26), (374, 36), (367, 59), c="mid")
    s.line((418, 38), (425, 60), (462, 88), c="mid")
    s.curve("M 457 44 Q 474 56 469 70 L 468 90", "mid")
    s.line((503, 48), (518, 64), (512, 71), (511, 101))
    s.line((535, 55), (550, 67), (543, 73), (539, 111), c="mid")
    s.line((415, 69), (471, 85), (602, 105), (772, 110), c="mid")
    s.line((361, 48), (429, 64), (504, 82), c="mid")
    s.panel((548, 76), (597, 77), (595, 96), (547, 87), c="mid")
    s.curve("M 621 84 Q 661 77 698 87 L 693 105 L 634 101 Z", "mid")
    s.line((602, 118), (741, 122), (848, 116), c="light")
    s.curve("M 528 25 Q 553 29 583 26 L 708 14", "mid")
    s.line((723, 19), (723, 14), (730, 11))
    s.curve("M 579 64 Q 714 71 835 46 Q 970 31 1077 38", "mid")
    s.curve("M 695 52 Q 825 24 1049 24", "light")
    s.line((748, 69), (851, 62), (1073, 63), c="mid")
    s.curve("M 592 57 Q 606 69 604 76 L 607 118", "mid")
    s.curve("M 710 42 Q 726 65 720 82 L 714 108 L 717 127", "mid")
    s.curve("M 807 84 Q 816 99 798 132", "mid")
    for x, a, b in [(807, 27, 83), (868, 20, 88), (952, 17, 91), (1031, 18, 94)]:
        s.curve(f"M {x} {a} Q {x + 15} 57 {x} {b}", "mid")
    s.panel((733, 91), (752, 83), (785, 85), (792, 94), (778, 106), (735, 105), c="mid")
    s.line((753, 84), (755, 104), c="mid")
    s.curve("M 882 101 Q 1053 114 1214 108")
    for x in (954, 1027, 1113, 1183, 1211):
        s.line((x, 101 if x < 1150 else 106), (x + 4, 114))
    s.line((1035, 120), (1141, 118), (1214, 115), c="mid")
    s.line((1055, 136), (1151, 137), (1315, 138))
    for x in (1085, 1126, 1151):
        s.line((x, 20), (x, 92))
    for x in (1176, 1192):
        s.line((x, 22), (x, 91))
    s.line((1211, 23), (1211, 90), w=2)
    s.line((1225, 24), (1225, 89))
    s.line((1281, 27), (1281, 86), w=2)


def stage1(p):
    _shell(p)
    halves = [Side(p, s) for s in (-1, 1)]
    for s in halves:
        _skin(s)
    for s in halves:
        _edges(s)
    p.path("M 185 406 Q 199 440 185 474", "ink", 2)
    for s in halves:
        _wing_structure(s)
        _longerons(s)


def _ports(s):
    # Quick-release panels, hinge saddles and flush circular access covers.
    for x, r, w, h in [
        (717, 151, 20, 10),
        (783, 181, 23, 12),
        (845, 159, 14, 10),
        (883, 221, 28, 17),
        (908, 323, 17, 11),
        (911, 367, 15, 11),
        (1110, 148, 18, 7),
        (1160, 173, 25, 11),
        (1224, 190, 23, 14),
    ]:
        s.panel(
            (x, r + 2),
            (x + 3, r),
            (x + w - 3, r),
            (x + w, r + 3),
            (x + w, r + h - 2),
            (x + w - 3, r + h),
            (x + 2, r + h),
            (x, r + h - 2),
            c="mid",
        )
        s.line((x + 4, r + h - 3), (x + 8, r + h - 3), c="mid")
    for x, r, a in [
        (755, 181, 5),
        (790, 222, 5),
        (830, 251, 4),
        (855, 322, 4),
        (866, 216, 4),
        (918, 186, 5),
        (1208, 186, 5),
        (1219, 216, 4),
    ]:
        s.oval(x, r, a, a, c="mid")
        s.line((x - 1, r), (x + 1, r), c="mid")
    for r in (158, 204, 218, 282, 313, 377, 407):
        x = round(932 + 30 * (r - 148) / 269)
        s.panel(
            (x - 5, r),
            (x + 15, r),
            (x + 23, r + 2),
            (x + 17, r + 5),
            (x - 5, r + 5),
            c="ink",
            fill="light",
        )
        s.line((x + 4, r + 2), (x + 12, r + 2), c="mid")
    for r in (177, 245, 349):
        x = round(1023 - (r - 137) * 14 / 280)
        s.line(
            (x - 25, r - 5),
            (x - 7, r - 5),
            (x - 7, r + 6),
            (x - 23, r + 6),
            (x - 25, r - 5),
            c="mid",
        )
        s.line((x - 17, r - 4), (x - 17, r + 5), c="mid")
    # Fastener rows echo the slat sweep, without outlining every panel.
    for i in range(17):
        x, r = 661 + 15 * i, 156 + 14.34 * i
        s.line((x, r), (x + 2, r + 1), c="mid")
    for x in range(908, 999, 16):
        s.line((x, 421), (x + 2, 421), c="mid")
    for i in range(7):
        s.line((1126 + 10 * i, 154 + 11 * i), (1128 + 10 * i, 155 + 11 * i), c="mid")
    s.line((907, 414), (963, 414), (978, 410), (1008, 410), c="mid")
    s.line((994, 418), (994, 425), (999, 425), (999, 418), c="ink")
    s.line((867, 423), (875, 423), c="red", w=2)


def _roundel(s):
    # Keep both stars pointing toward the nose.
    x, r = 888, 286
    for d in (-1, 1):
        s.wash(
            "red",
            (x - 6, r + 10 * d),
            (x - 6, r + 38 * d),
            (x + 5, r + 34 * d),
            (x + 5, r + 10 * d),
        )
    star = [
        (
            x + (19 if not i % 2 else 8) * cos(pi + i * pi / 5),
            r + (19 if not i % 2 else 8) * sin(pi + i * pi / 5),
        )
        for i in range(10)
    ]
    s.panel(*star, c="red", w=2, fill="red")
    for d in (-1, 1):
        s.line((x - 2, r + 15 * d), (x - 2, r + 33 * d), c="paper", w=2)


def _engine(s):
    # Metal overlaps at the fixed shroud and staggered segments of the nozzle.
    for i, r in enumerate((25, 32, 41, 50, 60, 69, 78, 86)):
        s.line((1076, r), (1126, r + 1), (1167, r + 1), (1201, r + 1), c="mid" if i % 3 else "ink")
    for x in (1092, 1117, 1135, 1144, 1158):
        s.line((x, 28), (x + 2, 28), c="ink")
        s.line((x, 82), (x + 2, 82), c="ink")
    s.line((1089, 35), (1122, 35), c="paper", w=2)
    s.line((1130, 44), (1164, 44), c="paper", w=3)
    s.line((1173, 34), (1199, 34), c="light", w=3)
    s.line((1173, 45), (1199, 45), c="paper", w=2)
    s.line((1173, 74), (1199, 74), c="ink", w=2)
    for i in range(9):
        r = 24 + 8 * i
        t = 28 + 7 * i
        s.line((1204, r), (1225, r), (1241, t + 1), (1287, t), c="ink")
    for i in range(8):
        r, t = 24 + 8 * i, 28 + 7 * i
        s.line(
            (1228, r + 2), (1240, t + 3), (1279, t + 2), c="paper" if i in (1, 2, 3, 5) else "light"
        )
        s.line((1215, r + 4), (1221, r + 4), c="ink")
        s.line((1279, t + 4), (1284, t + 4), c="ink")
    s.line((1206, 29), (1206, 84), c="light")
    s.line((1285, 33), (1285, 81), c="ink", w=2)


def _hatches(s):
    # Intake shoulders, wing root and curved engine-access doors.
    s.oval(579, 85, 6, 4, c="mid")
    s.line((558, 81), (558, 88), c="mid")
    s.line((645, 92), (674, 92), (673, 98), (646, 98), (645, 92), c="mid")
    s.line((485, 82), (497, 84), w=2)
    for i in range(8):
        x = 561 + 7 * i
        s.line((x, 60), (x + 3, 65), c="mid")
    for x, r, w, h in [
        (628, 36, 17, 6),
        (758, 54, 29, 11),
        (820, 46, 22, 9),
        (881, 48, 31, 10),
        (965, 44, 48, 13),
        (896, 71, 12, 6),
        (978, 73, 18, 8),
        (1051, 47, 13, 13),
    ]:
        s.panel(
            (x, r + 1),
            (x + w - 2, r),
            (x + w, r + h - 2),
            (x + w - 2, r + h),
            (x + 2, r + h),
            c="mid",
        )
        s.line((x + 4, r + 4), (x + 7, r + 4), c="mid")
    for x, r in ((740, 62), (852, 76), (929, 74), (1008, 67), (1053, 33), (1121, 109)):
        s.oval(x, r, 5, 4, c="mid")
    s.line((974, 51), (986, 51), c="mid")
    for x in range(1019, 1036, 4):
        s.line((x, 69), (x + 1, 80), c="mid")
    for x in range(867, 1003, 15):
        s.line((x, 38), (x + 2, 38), c="mid")
    s.line((858, 100), (933, 102), (1046, 105), (1171, 108), c="paper", w=2)
    s.line((1095, 108), (1179, 111), c="light", w=2)
    s.line((1151, 105), (1151, 114))
    s.line((1204, 108), (1225, 110))
    s.line((1289, 118), (1317, 121), (1316, 127), (1289, 126), (1289, 118))
    s.line((1294, 122), (1313, 123), c="paper")


def _keel(p):
    p.line([(743, 440), (802, 440), (833, 434), (905, 434), (934, 440), (1141, 440)], "mid", 1)
    p.line([(802, 440), (833, 446), (905, 446), (934, 440)], "mid", 1)
    p.rect(855, 437, 890, 443, "mid", 1)
    p.rect(1045, 432, 1084, 448, "mid", 1)
    p.line([(1156, 440), (1370, 440)], "mid", 1)
    for x, d in [
        (751, 24),
        (938, 15),
        (1017, 14),
        (1100, 14),
        (1154, 14),
        (1192, 14),
        (1233, 14),
        (1300, 11),
        (1337, 9),
        (1370, 7),
    ]:
        p.line([(x, 440 - d), (x, 440 + d)], "mid" if x < 1150 else "ink", 1)
    p.line([(1244, 434), (1291, 434)], "paper", 2)
    p.line([(1305, 445), (1331, 445)], "mid", 2)
    p.line([(1339, 437), (1362, 437)], "paper", 2)
    p.line([(1384, 440), (1392, 440)], "mid", 2)
    p.line([(476, 440), (522, 440)], "mid", 1)
    p.rect(526, 429, 543, 451, "mid", 1)
    p.line([(552, 440), (703, 440)], "light", 1)
    p.line([(695, 432), (713, 432), (719, 437), (719, 443), (713, 448), (695, 448)], "mid", 1)
    for x in range(560, 684, 13):
        d = 29 - (x - 560) * 0.084
        for sign in (-1, 1):
            p.line([(x, 440 + sign * d), (x + 2, 440 + sign * d)], "mid", 1)


def _flightdeck(p):
    # Sensor ball to starboard, retractable probe door to port.
    p.oval(236, 418, 6, 6, "ink", 1, "steel")
    p.oval(234, 416, 2, 2, None, 1, "paper")
    p.path("M 211 454 L 247 454 L 253 459 L 247 465 L 215 465 L 211 460 Z", "mid", 1)
    p.line([(215, 459), (242, 459)], "mid", 2)
    p.line([(244, 438), (267, 424), (282, 424)], "paper", 3)
    p.line([(240, 440), (286, 440)], "ink", 1)
    p.path("M 244 444 Q 266 449 284 447 L 284 456 Q 260 455 244 444 Z", None, fill="steel")
    p.line([(251, 443), (263, 446), (283, 446)], "mid", 1)
    for x in (296, 381):
        p.poly([(x + 2, 424), (x + 30, 423), (x + 16, 431), (x + 2, 431)], None, 1, "steel")
        p.poly([(x + 9, 456), (x + 49, 445), (x + 54, 454)], None, 1, "steel")
        p.line([(x + 4, 430), (x + 19, 424), (x + 36, 423)], "paper", 2)
        p.line([(x + 11, 432), (x + 11, 448), (x + 19, 451)], "ink", 2)
        p.line([(x + 16, 435), (x + 16, 445)], "mid", 2)
        p.poly(
            [
                (x + 19, 440),
                (x + 26, 430),
                (x + 38, 427),
                (x + 49, 430),
                (x + 51, 450),
                (x + 39, 453),
                (x + 26, 450),
            ],
            "ink",
            1,
            "mid",
        )
        p.rect(x + 42, 429, x + 51, 451, "ink", 1, "ink")
        p.oval(x + 33, 440, 9, 8, "ink", 1, "paper")
        p.line([(x + 29, 434), (x + 26, 437), (x + 26, 443), (x + 29, 446)], "mid", 2)
        p.line([(x + 46, 433), (x + 46, 447)], "light", 2)
        p.line([(x + 37, 437), (x + 37, 443)], "light", 1)
    p.line([(359, 420), (355, 429), (355, 451), (359, 460)], "ink", 2)
    p.line([(375, 419), (375, 461)], "ink", 3)
    p.line([(446, 433), (443, 438), (443, 442), (446, 447)], "ink", 2)
    p.poly([(397, 470), (410, 470), (404, 477)], "red", 1)
    p.line([(337, 471), (351, 471)], "mid", 1)


def _labels(p):
    labels = [
        ("A", 68, 259, [(84, 259), (127, 259), (156, 426)]),
        ("B", 292, 158, [(308, 158), (362, 158), (407, 419)]),
        ("C", 233, 669, [(249, 669), (389, 669), (519, 532)]),
        ("F", 1360, 671, [(1360, 655), (1360, 577), (1254, 497)]),
    ]
    for _, x, y, points in labels:
        p.line(points, "blue", 2)
        a, b = points[-1]
        p.oval(a, b, 4, 4, "blue", 1, "blue")
        p.oval(x, y, 16, 16, "blue", 2)
    for letter, x, y, _ in labels:
        p.text(x, y - 8, letter, 22, "ink", "arialbd.ttf", "center")


def stage2(p):
    for sign in (-1, 1):
        s = Side(p, sign)
        _ports(s)
        _roundel(s)
        _engine(s)
        _hatches(s)
    _keel(p)
    _flightdeck(p)
    _labels(p)
