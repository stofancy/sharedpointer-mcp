"""View titles, detail references and identification key for the J-16 plate."""


def _slash(p, x, top, bottom):
    # The same rake as the dividing stroke in the running head.
    p.poly([(x + 6, top), (x + 11, top), (x + 5, bottom), (x, bottom)], None, fill="blue")


def stage1(p):
    p.line([(42, 147), (3029, 147)], "ink", 2)
    p.line([(42, 1105), (3029, 1105)], "ink", 2)
    p.line([(1506, 613), (3029, 613)], "light", 1)
    p.line([(1485, 161), (1485, 1088)], "light", 1)
    p.line([(2264, 631), (2264, 1088)], "light", 1)
    for x in range(536, 2537, 500):
        p.line([(x, 1123), (x, 1445)], "light", 1)
    p.line([(42, 1464), (3029, 1464)], "light", 2)

    # Keep all four tab shapes identical, with one baseline per row.
    views = (
        (48, 178, "01", "整机俯视", "PLAN VIEW"),
        (1506, 178, "02", "左侧视图", "SIDE VIEW"),
        (1506, 648, "03", "正前视图", "FRONT VIEW"),
        (2288, 648, "04", "正后视图", "REAR VIEW"),
    )
    for x, y, n, name, en in views:
        p.rect(x, y - 17, x + 52, y + 17, None, fill="ink")
        p.text(x + 75, y - 14, name, 30)
    for x, y, n, name, en in views:
        p.text(x + 26, y - 8, n, 26, "paper", "consolab.ttf", "center")
    for x, y, n, name, en in views:
        p.text(x + 214, y - 5, en, 24, "mid", "consolab.ttf")
    for x, y, n, name, en in views:
        _slash(p, x + 55, y - 17, y + 17)
    p.poly([(42, 145), (369, 145), (368, 150), (42, 150)], None, fill="blue")


def _key(p):
    # Three silhouette cues shown from the most informative direction.
    p.path("M 548 1503 Q 558 1489 579 1489 L 597 1489 Q 610 1489 620 1503 Z", "ink", 2, "ice")
    p.path("M 542 1504 H 627 M 560 1494 L 565 1503 M 583 1489 L 585 1503", "ink", 2)
    for sign in (-1, 1):
        x = 1085
        p.poly(
            [
                (x + sign * 13, 1505),
                (x + sign * 18, 1483),
                (x + sign * 23, 1483),
                (x + sign * 20, 1505),
            ],
            None,
            fill="ink",
        )
    p.path("M 1047 1504 L 1068 1502 L 1085 1505 L 1102 1502 L 1123 1504", "ink", 2)
    for x in (1568, 1602):
        p.oval(x, 1497, 13, 13, "ink", 2)
        p.oval(x, 1497, 8, 8, None, fill="ink")

    key = (
        (64, "识别要点", "IDENTIFICATION"),
        (642, "串列双座", "TANDEM SEATS"),
        (1142, "双垂尾", "TWIN FINS"),
        (1642, "双发", "TWIN ENGINES"),
    )
    for x, zh, en in key:
        p.text(x, 1485, zh, 23)
    for x, zh, en in key:
        p.text(x + len(zh) * 23 + 16, 1491, en, 21, "mid", "consolab.ttf")
    p.text(2845, 1485, "外形示意图，非等比例", 23, "mid", "msyhbd.ttc", "right")
    p.text(3029, 1489, "NOT TO SCALE", 22, "mid", "consolab.ttf", "right")
    _slash(p, 42, 1481, 1511)
    _slash(p, 2857, 1481, 1511)
    for i, color in enumerate(("ink", "mid", "light", "steel", "ice", "blue")):
        x = 2048 + i * 34
        p.rect(x, 1489, x + 30, 1505, None, fill=color)
    p.oval(2286, 1497, 10, 10, "steel", 2)
    p.line([(2270, 1497), (2302, 1497)], "ink", 1)
    p.line([(2286, 1481), (2286, 1513)], "ink", 1)


def stage2(p):
    details = (
        ("A", "机鼻与光电整流罩", "NOSE & EO FAIRING"),
        ("B", "串列双座舱盖", "TANDEM CANOPY"),
        ("C", "进气口", "AIR INTAKE"),
        ("D", "前起落架", "NOSE GEAR"),
        ("E", "垂尾", "VERTICAL FIN"),
        ("F", "尾喷口", "EXHAUST NOZZLE"),
    )
    for i in range(6):
        p.oval(65 + i * 500, 1140, 16, 16, "blue", 2)
    for i, (letter, zh, en) in enumerate(details):
        x = 65 + i * 500
        p.text(x, 1132, letter, 22, "ink", "arialbd.ttf", "center")
        p.text(x + 32, 1127, zh, 26)
    for i, (letter, zh, en) in enumerate(details):
        p.text(111 + i * 500 + len(zh) * 26, 1135, en, 21, "mid", "consolab.ttf")
    _key(p)
