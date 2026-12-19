"""Lettering, registration and cross-references for the common plate."""


def badge(p, x, y, s, r=19):
    p.oval(x, y, r, r, c="blue", w=3)
    p.text(x, y - 9, s, 24, "ink", "arialbd.ttf", "center")


def heading(p, x, y, n, name, en):
    p.rect(x, y + 1, x + 51, y + 33, c=None, fill="ink")
    p.text(x + 26, y + 9, n, 22, "paper", "consolab.ttf", "center")
    w, _ = p.text(x + 68, y + 4, name, 27, "ink")
    p.text(x + 88 + w, y + 11, en, 20, "mid", "consolab.ttf")


def stage1(p):
    p.text(57, 31, "J-16", 105, "ink", "arialbd.ttf")
    p.line([(302, 32), (302, 109)], "blue", 5)
    p.text(339, 33, "歼-16  双座多用途战斗机", 45)
    p.text(341, 91, "SHENYANG   /   MULTIROLE FIGHTER", 23, "mid", "consolab.ttf")
    p.text(2218, 37, "外形识别手册", 38, "ink", "msyhbd.ttc", "right")
    p.text(2219, 89, "AIRFRAME RECOGNITION", 22, "mid", "consolab.ttf", "right")
    p.line([(2251, 31), (2251, 108)], "light", 2)
    p.text(2503, 40, "图版  01  /  01", 31, "ink", "msyhbd.ttc", "right")
    for k in range(11):
        x = 2293 + k * 19
        p.poly(
            [(x, 108), (x + 9, 87), (x + 19, 87), (x + 10, 108)],
            c=None,
            fill="blue" if k <= 2 else "light",
        )
    p.line([(57, 136), (2502, 136)], "ink", 3)
    p.line([(57, 136), (299, 136)], "blue", 5)
    p.line([(1384, 159), (1384, 1042)], "light", 1)
    p.line([(1424, 563), (2502, 563)], "light", 1)
    heading(p, 58, 159, "01", "整机俯视", "PLAN VIEW")
    heading(p, 1424, 159, "02", "左侧视图", "SIDE VIEW")
    heading(p, 1424, 579, "03", "正前视图", "FRONT VIEW")
    p.line([(57, 1066), (2502, 1066)], "ink", 2)
    for x, title, en, letter in [
        (80, "串列双座舱盖", "TANDEM CANOPY", "A"),
        (908, "双侧进气口", "TWIN AIR INTAKES", "B"),
        (1736, "尾喷口与尾锥", "NOZZLES & TAIL BOOM", "C"),
    ]:
        badge(p, x, 1101, letter)
        w, _ = p.text(x + 36, 1087, title, 27)
        p.text(x + 51 + w, 1094, en, 20, "mid", "consolab.ttf")
    for x in [864, 1692]:
        p.line([(x, 1086), (x, 1357)], "light", 1)
    p.line([(57, 1370), (2502, 1370)], "light", 2)
    p.text(59, 1392, "双发   /   串列双座   /   双垂尾", 22, "mid", "msyhbd.ttc")
    p.text(2503, 1393, "外形示意图     /     NOT TO SCALE", 22, "mid", "msyhbd.ttc", "right")


def stage2(p):
    for x, y, t in [(148, 182, "A"), (148, 658, "B"), (1232, 658, "C")]:
        badge(p, 66 + x, 205 + y, t, 20)
