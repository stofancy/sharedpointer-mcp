"""Two orthographic views for the J-16 sheet. All coordinates are panel-local."""

import re
from math import cos, pi, sin


def _side_airframe(p):
    # Flight configuration. Tip, canopy, rail and nozzle stations match the plan.
    # Far edge of the twin fin, close to projection of the near one.
    p.path("M 755 153 L 865 48 L 930 48 L 934 56", c="mid", w=2)
    p.path("M 700 164 Q 752 149 781 132 L 868 52 L 934 52 L 952 156 L 974 174", w=3)
    p.poly([(861, 59), (869, 53), (933, 53), (935, 63), (858, 63)], c=None, fill="light")
    p.poly([(913, 78), (937, 78), (950, 154), (912, 154)], c=None, fill="light")
    # Dorsal taper and the long central tail boom.
    p.path(
        "M 349 139 C 412 139 480 157 562 159 Q 685 164 764 160 L 940 160 L 972 169 L 1009 171 L 1052 175 Q 1068 176 1068 180 Q 1065 184 1053 184 L 1014 186",
        w=3,
    )
    p.path("M 975 177 L 1055 178 L 1063 181 L 1012 185 L 981 184 Z", c=None, fill="light")
    # Forebody, ogival radome and lower fuselage.
    p.path("M 10 222 C 49 196 100 178 176 163 L 187 161 L 293 156 L 356 141", w=3)
    p.path(
        "M 10 222 Q 55 229 126 228 L 204 227 Q 231 227 257 230 L 328 231 Q 359 231 397 226 L 428 222",
        w=3,
    )
    p.path(
        "M 16 222 C 55 196 100 179 133 175 Q 139 199 136 227 Q 57 229 16 222 Z",
        c=None,
        fill="light",
    )
    p.path("M 10 222 Q 64 208 134 202 Q 105 213 64 219 L 15 223 Z", c=None, fill="mid")
    p.path("M 133 174 Q 141 201 136 228", w=2)
    p.path(
        "M 137 211 C 253 200 308 218 438 205 L 423 221 Q 366 232 321 230 L 255 229 Q 203 224 137 227 Z",
        c=None,
        fill="light",
    )
    # Two-seat canopy. The rear seat is mounted a little higher.
    p.path(
        "M 174 164 Q 203 144 239 128 C 260 119 276 125 290 120 C 309 113 329 113 343 125 L 360 140 L 334 151 Q 267 151 210 162 Z",
        w=3,
        fill="light",
    )
    p.path("M 187 160 Q 213 141 241 130 Q 261 122 274 125 Q 228 142 220 156 Z", c=None, fill="blue")
    p.path("M 281 125 Q 309 111 332 122 Q 315 123 290 139 Z", c=None, fill="blue")
    p.path("M 167 164 L 212 158 Q 294 145 349 147 L 362 141", w=2)
    # Underwing intake, engine nacelle and ventral strake.
    p.path(
        "M 389 207 L 416 262 Q 479 268 547 267 L 640 263 Q 700 258 775 243 L 846 235 L 889 235", w=3
    )
    p.path(
        "M 414 254 L 599 249 L 712 236 L 849 207 L 876 209 L 877 232 L 786 240 Q 674 266 548 265 L 417 261 Z",
        c=None,
        fill="light",
    )
    p.poly([(393, 209), (413, 209), (435, 262), (417, 260)], c="ink", w=2, fill="mid")
    p.path("M 761 244 L 799 244 L 869 294 L 910 294 L 886 234 L 843 232", w=3)
    p.poly([(807, 245), (869, 291), (905, 291), (880, 252), (856, 237)], c=None, fill="light")
    # Exhaust stacked behind the stabilator.
    p.path("M 844 208 L 884 182 L 913 182 L 960 188 L 960 229 L 912 236 L 884 236 L 847 234", w=3)
    p.poly(
        [
            (863, 208),
            (887, 185),
            (914, 185),
            (957, 190),
            (957, 227),
            (914, 234),
            (886, 234),
            (858, 230),
        ],
        c=None,
        fill="mid",
    )
    p.poly([(881, 207), (958, 203), (958, 213), (880, 220)], c=None, fill="light")
    p.path("M 958 189 L 964 191 L 964 227 L 958 229 Z", w=2, fill="ink")
    # Stabilator, then the projected wing and narrow empty tip rail.
    p.path(
        "M 782 186 Q 834 175 882 174 L 960 174 L 1018 183 L 1022 187 L 950 191 L 881 194 L 812 199 Z",
        w=2,
        fill="paper",
    )
    p.path("M 836 191 L 1018 185 L 953 190 L 850 196 Z", c=None, fill="light")
    p.path(
        "M 234 194 C 306 187 403 183 489 181 L 655 181 Q 717 181 770 186 L 866 191 L 875 195 L 817 199 L 667 204 L 531 207 L 411 203 L 330 197 Z",
        w=2,
        fill="paper",
    )
    p.path("M 260 193 L 580 191 L 869 195 L 666 203 L 531 206 L 415 202 Z", c=None, fill="light")
    p.path(
        "M 708 196 L 723 192 L 811 193 L 821 197 L 819 200 L 718 201 L 708 199 Z", w=2, fill="paper"
    )


def _star(p, x, y, r):
    pts = []
    for i in range(10):
        a = -pi / 2 + i * pi / 5
        radius = r if i % 2 == 0 else 0.43 * r
        pts.append((round(x + radius * cos(a)), round(y + radius * sin(a))))
    p.poly(pts, c="red", w=1, fill="red")


def _side_details(p):
    # Longitudinal panel lines and small flush service panels.
    p.path("M 21 221 Q 91 202 136 201 L 185 198 L 235 194", c="mid", w=1)
    p.path("M 142 173 Q 149 201 143 227", w=1)
    p.line([(168, 168), (173, 201), (171, 226)], c="mid", w=1)
    p.line([(176, 166), (183, 187), (228, 184), (235, 170)], c="mid", w=1)
    p.path("M 158 192 L 220 184 L 217 190 L 163 197 L 158 196 Z", w=1)
    p.path("M 197 203 L 205 203 L 210 216 L 299 216 L 309 225", c="mid", w=1)
    p.path("M 221 208 L 241 208 L 243 215 L 224 215 Z", w=1)
    p.path("M 255 219 L 315 219 L 322 228", w=1)
    p.line([(274, 161), (275, 185)], c="mid", w=1)
    p.line([(327, 156), (331, 181)], c="mid", w=1)
    p.line([(352, 154), (370, 154), (384, 168), (381, 179), (357, 179), (352, 154)], c="mid", w=1)
    p.line([(338, 199), (343, 212), (382, 212), (387, 204)], c="mid", w=1)
    p.path("M 225 167 Q 310 151 360 151 Q 410 148 477 162 L 546 167", c="mid", w=1)
    p.path("M 409 151 L 426 172 L 554 171 L 565 160", w=1)
    p.line([(443, 157), (452, 167), (491, 167)], c="mid", w=1)
    p.line([(506, 159), (517, 171)], c="mid", w=1)
    p.line([(555, 171), (650, 172), (676, 162)], c="mid", w=1)
    p.line([(581, 162), (592, 171)], c="mid", w=1)
    p.path("M 293 185 Q 323 179 374 177 L 424 177", c="mid", w=1)
    # Optical sensor ahead of windscreen, and glazing structure.
    p.path("M 161 166 Q 163 157 171 157 Q 177 157 180 163 Z", w=2, fill="mid")
    p.path("M 210 151 Q 214 140 229 135 L 233 155", w=2)
    p.path("M 232 135 L 237 154", w=2)
    p.path("M 274 123 Q 281 134 281 150 L 288 149 Q 288 136 281 122 Z", w=2, fill="paper")
    p.path("M 335 121 L 346 144", w=2)
    p.path(
        "M 244 152 L 242 147 L 249 142 L 250 137 L 261 136 L 263 143 L 267 150 Z", w=1, fill="mid"
    )
    p.path(
        "M 298 148 L 298 140 L 304 136 L 305 129 L 316 128 L 319 139 L 324 147 Z", w=1, fill="mid"
    )
    p.path("M 242 134 Q 255 127 269 128", c="paper", w=2)
    p.path("M 294 123 Q 312 117 323 121", c="paper", w=2)
    p.line([(186, 159), (221, 155)], w=1)
    p.line([(193, 170), (207, 170), (201, 181), (193, 170)], c="red", w=2)
    p.line([(288, 165), (299, 165), (294, 174), (288, 165)], c="red", w=1)
    # Intake duct edge, service panels and wing hinge lines.
    p.line([(404, 213), (421, 255)], c="light", w=2)
    p.line([(424, 207), (442, 263)], w=1)
    p.path("M 431 212 L 493 214 L 516 261", w=1)
    p.path("M 446 222 L 485 222 L 495 249 L 455 249 Z", c="mid", w=1)
    for x in range(452, 484, 6):
        p.line([(x, 226), (x + 6, 243)], c="mid", w=1)
    p.path("M 517 209 L 522 243 L 543 266", w=1)
    p.line([(519, 212), (569, 212), (581, 247), (524, 246)], c="mid", w=1)
    p.line([(545, 213), (552, 245)], c="mid", w=1)
    p.path("M 597 208 L 600 238 L 627 239 L 641 209 Z", w=1)
    p.line([(612, 210), (614, 226), (629, 226), (633, 209)], c="mid", w=1)
    p.line([(660, 205), (650, 233), (704, 230), (721, 202)], c="mid", w=1)
    p.line([(669, 259), (683, 235), (782, 221), (812, 199)], w=1)
    p.path("M 540 253 L 606 251 Q 700 246 779 231 L 842 219", c="mid", w=1)
    p.line([(732, 201), (722, 226), (776, 218), (790, 201)], c="mid", w=1)
    for x in (715, 736, 757):
        p.line([(x, 232 - (x - 715) // 6), (x - 8, 251 - (x - 715) // 6)], c="mid", w=1)
    p.path("M 293 193 Q 365 191 414 191 L 615 188 L 725 190", w=1)
    p.line([(390, 185), (416, 202)], c="mid", w=1)
    p.line([(494, 182), (527, 205)], w=1)
    p.line([(610, 183), (648, 203)], c="mid", w=1)
    p.line([(720, 196), (811, 196)], c="mid", w=1)
    p.line([(731, 193), (731, 200)], w=1)
    p.line([(795, 194), (795, 200)], w=1)
    p.line([(713, 196), (720, 196)], c="red", w=2)
    # Tail, rudder hinge, low-contrast service panels and fin insignia.
    p.path("M 737 159 L 790 140 L 859 64 L 935 64", w=2)
    p.path("M 788 158 L 845 102 L 916 102", c="mid", w=1)
    p.line([(885, 65), (890, 95), (887, 149), (830, 155), (798, 156)], c="mid", w=1)
    p.line([(914, 68), (914, 151), (949, 151)], w=2)
    p.line([(914, 116), (945, 116)], w=1)
    p.line([(815, 155), (839, 132), (874, 132), (873, 150)], c="mid", w=1)
    p.line([(769, 162), (822, 170), (951, 170)], w=1)
    p.line([(800, 158), (836, 161), (949, 161)], c="mid", w=1)
    p.poly([(865, 77), (888, 77), (886, 82), (861, 82)], c=None, fill="mid")
    p.line([(847, 111), (865, 111)], c="red", w=3)
    p.line([(884, 111), (902, 111)], c="red", w=3)
    _star(p, 875, 111, 13)
    p.line([(801, 245), (843, 239), (895, 287)], c="mid", w=1)
    p.line([(857, 285), (905, 285)], w=1)
    p.line([(913, 174), (963, 180), (1002, 184)], w=1)
    p.line([(976, 171), (979, 176)], w=1)
    p.line([(1039, 175), (1040, 184)], w=1)
    # Nozzle petals and converging contours.
    for x in (872, 884, 891, 905, 918):
        p.line([(x, 195), (x, 233)], w=1)
    for y in (198, 203, 209, 215, 221, 227):
        p.line([(890, y), (915, y), (958, round(209 + (y - 209) * 0.83))], w=1)
    for x in (925, 936, 947):
        p.line([(x, 194), (x + 4, 207), (x, 228)], c="light", w=1)


class _Half:
    """Mirror complete paths, including control points, about the nose centre."""

    def __init__(self, p, reflected):
        self.p = p
        self.reflected = reflected

    def x(self, x):
        return 1080 - x if self.reflected else x

    def line(self, points, **kwargs):
        self.p.line([(self.x(x), y) for x, y in points], **kwargs)

    def poly(self, points, **kwargs):
        self.p.poly([(self.x(x), y) for x, y in points], **kwargs)

    def path(self, s, **kwargs):
        if self.reflected:
            s = re.sub(r"(\d+) (\d+)", lambda m: f"{self.x(int(m[1]))} {m[2]}", s)
        self.p.path(s, **kwargs)

    def oval(self, x, y, rx, ry, **kwargs):
        self.p.oval(self.x(x), y, rx, ry, **kwargs)


def _front_half(h):
    # A narrow outward cant reads as two distinct fins in head-on projection.
    h.path(
        "M 370 632 L 370 589 L 367 531 L 365 461 L 367 451 L 378 451 L 380 461 L 387 547 L 398 602 L 412 636 Z",
        w=3,
    )
    h.path(
        "M 369 455 L 376 455 L 381 535 L 393 612 L 399 629 L 383 629 L 375 536 Z",
        c=None,
        fill="light",
    )
    h.path("M 370 456 L 377 456 L 377 472 L 370 472 Z", c=None, fill="mid")
    # Tailplane behind the wing, ventral strake below.
    h.path("M 373 614 L 317 616 L 225 630 L 223 633 L 293 630 L 369 629", w=2)
    h.poly([(232, 631), (322, 617), (369, 616), (369, 628)], c=None, fill="light")
    h.path("M 390 681 L 376 755 L 357 810 L 365 812 L 401 759 L 412 727 Z", w=2, fill="light")
    # Thin wing, pronounced root blend and slightly drooping tip.
    h.path(
        "M 491 595 Q 475 616 434 624 L 383 631 Q 294 638 216 647 L 32 668 L 31 675 L 202 661 L 306 656 Q 358 653 386 669 L 400 683 L 475 686 L 494 655",
        w=3,
    )
    h.path(
        "M 33 673 L 267 648 L 365 639 Q 441 634 487 609 L 480 649 L 469 671 L 395 673 Q 363 650 303 655 L 203 660 Z",
        c=None,
        fill="light",
    )
    h.path(
        "M 13 667 L 30 666 L 39 668 L 39 675 L 31 677 L 13 676 L 10 673 L 10 669 Z",
        w=2,
        fill="light",
    )
    h.path("M 13 670 L 20 670 L 20 674 L 13 674 Z", c=None, fill="mid")
    # Empty hardpoints are intentionally short in this projection.
    for x, y, depth in [(150, 666, 9), (239, 659, 13), (312, 656, 15)]:
        h.poly(
            [(x - 5, y), (x + 5, y - 1), (x + 4, y + depth), (x - 3, y + depth)],
            c="ink",
            w=2,
            fill="light",
        )
    # Separately outlined intake lips, inlet ramps and recessed throat.
    h.path(
        "M 390 655 Q 437 647 479 653 L 490 670 L 480 738 L 470 757 L 395 765 L 383 750 L 378 681 Z",
        w=3,
        fill="paper",
    )
    h.poly([(389, 657), (442, 651), (478, 654), (485, 667), (384, 677)], c=None, fill="mid")
    h.poly(
        [(385, 681), (397, 667), (471, 662), (479, 671), (470, 743), (397, 751)], w=2, fill="mid"
    )
    h.poly(
        [(393, 685), (401, 676), (470, 671), (468, 708), (462, 731), (401, 738)], c=None, fill="ink"
    )
    h.poly([(402, 738), (462, 731), (472, 742), (398, 750)], c=None, fill="light")
    h.poly(
        [(382, 691), (388, 729), (397, 753), (467, 748), (470, 755), (396, 763), (385, 750)],
        c=None,
        fill="light",
    )
    h.path("M 482 663 L 495 661 L 513 706 L 497 725 L 480 731 Z", w=2, fill="light")


def _front_body(p):
    # Shoulder fairings meet the canopy and the radome on either side.
    p.path(
        "M 461 633 Q 477 612 493 592 L 503 578 Q 540 553 577 578 L 587 592 Q 603 612 619 633 L 594 687 L 486 687 Z",
        w=2,
        fill="paper",
    )
    p.path(
        "M 490 610 Q 494 562 515 548 Q 540 530 565 548 Q 586 563 590 610 L 581 623 L 499 623 Z",
        w=3,
        fill="light",
    )
    p.path("M 496 600 Q 500 550 540 542 Q 517 553 510 598 Z", c=None, fill="blue")
    p.path("M 558 552 Q 580 564 585 601 L 572 596 Q 570 568 558 552 Z", c=None, fill="blue")
    p.path(
        "M 501 612 Q 508 591 520 587 L 520 568 Q 540 557 560 568 L 560 588 Q 573 594 579 611 Z",
        w=2,
        fill="mid",
    )
    p.path("M 493 612 Q 540 591 587 612 L 583 625 L 493 623 Z", w=2, fill="light")
    # The J-16 has a smooth nose. No axial probe.
    p.path(
        "M 540 608 C 503 608 479 632 479 670 C 479 705 505 731 540 732 C 575 731 601 705 601 670 C 601 632 577 608 540 608 Z",
        w=3,
        fill="light",
    )
    p.path(
        "M 482 663 C 487 627 516 612 541 612 C 555 612 578 620 586 635 Q 528 611 482 663 Z",
        c=None,
        fill="paper",
    )
    p.path(
        "M 484 687 C 504 717 578 721 597 684 Q 586 727 540 730 Q 496 727 484 687 Z",
        c=None,
        fill="mid",
    )
    p.path("M 499 721 Q 540 752 581 721 L 568 738 Q 540 748 512 738 Z", w=2, fill="light")
    # Starboard optical fairing, on the viewer's left.
    p.path("M 510 614 L 509 603 Q 501 589 488 599 Q 481 605 484 619 L 500 622 Z", w=2, fill="mid")


def _front_half_details(h):
    # Tail leading edge, cap and rudder breaks.
    h.line([(368, 473), (379, 472)], w=1)
    h.path("M 371 482 Q 378 562 377 610 L 385 628", c="mid", w=1)
    h.line([(382, 528), (385, 579), (392, 613)], w=1)
    h.line([(371, 556), (386, 555)], c="mid", w=1)
    h.line([(372, 592), (393, 589)], c="mid", w=1)
    h.line([(250, 630), (332, 622), (366, 622)], c="mid", w=1)
    h.line([(304, 619), (306, 629)], w=1)
    h.line([(361, 807), (384, 758)], c="mid", w=1)
    # Tapered leading edge, root folds and wing stations.
    h.path("M 44 670 L 211 654 Q 327 642 372 642 Q 425 642 470 622", w=1)
    h.path("M 220 657 Q 336 641 377 650 L 389 654", c="mid", w=1)
    h.path("M 325 637 Q 391 635 421 630 L 466 617", c="mid", w=1)
    for x, y, depth in [
        (79, 663, 6),
        (143, 656, 9),
        (220, 647, 11),
        (292, 639, 16),
        (349, 634, 22),
    ]:
        h.line([(x, y), (x + 5, y + depth)], w=1)
    h.line([(33, 669), (33, 674)], c="ink", w=1)
    h.line([(19, 668), (26, 668)], c="red" if h.reflected else "blue", w=2)
    for x, y, depth in [(150, 666, 9), (239, 659, 13), (312, 656, 15)]:
        h.line([(x - 2, y + depth - 3), (x + 3, y + depth - 3)], w=1)
    # Dividing lip, ramp steps, lateral shadows and bottom contour.
    h.line([(388, 662), (473, 657)], w=2)
    h.line([(397, 668), (393, 650), (450, 647), (475, 653)], w=1)
    h.line([(403, 655), (445, 652), (467, 653)], c="paper", w=1)
    h.path("M 383 680 L 388 710 L 398 749 L 470 742 L 478 690", w=2)
    h.line([(394, 686), (470, 679)], c="light", w=2)
    h.line([(398, 689), (467, 683)], c="mid", w=1)
    h.line([(398, 694), (467, 688)], c="mid", w=1)
    h.line([(401, 731), (463, 725)], c="mid", w=1)
    h.line([(401, 741), (463, 735)], w=1)
    h.line([(406, 757), (461, 751)], c="mid", w=1)
    h.line([(382, 685), (385, 678), (393, 681)], w=1)
    h.line([(484, 671), (478, 720), (473, 742)], w=1)
    h.line([(470, 630), (480, 625), (487, 633), (478, 646)], c="mid", w=1)
    h.path("M 449 639 L 467 634 L 475 639 L 475 649", w=1)
    h.line([(440, 631), (446, 637)], c="mid", w=1)
    h.line([(395, 746), (400, 756)], w=1)
    # Canopy rail seen through the windscreen.
    h.path("M 496 599 Q 502 553 535 547", w=1)
    h.path("M 511 596 Q 515 563 537 558", c="paper", w=2)
    h.line([(516, 570), (519, 589), (514, 596)], w=1)


def _front_details(p):
    p.path("M 510 610 Q 540 598 576 612", w=2)
    p.path(
        "M 527 582 L 527 574 Q 540 567 553 574 L 553 590 L 545 596 L 535 596 L 527 590 Z",
        w=1,
        fill="ink",
    )
    p.path("M 529 578 Q 538 572 548 575", c="blue", w=2)
    p.line([(524, 565), (537, 560), (551, 563)], c="paper", w=2)
    p.oval(496, 607, 8, 8, w=2, fill="ink")
    p.oval(493, 604, 3, 3, c=None, fill="blue")
    p.path("M 483 671 C 489 634 521 617 550 620", c="mid", w=1)
    p.path("M 596 661 Q 601 693 574 713", c="mid", w=1)
    p.path("M 496 701 Q 540 725 584 701", c="mid", w=1)
    p.path("M 514 688 Q 540 692 565 688", c="mid", w=1)
    p.line([(535, 737), (545, 737)], w=2)


def stage1(p):
    _side_airframe(p)
    for reflected in (False, True):
        _front_half(_Half(p, reflected))
    _front_body(p)


def stage2(p):
    _side_details(p)
    for reflected in (False, True):
        _front_half_details(_Half(p, reflected))
    _front_details(p)
