"""Paint plate of twelve independently authored contributions. Coordinates local to each panel."""

import sys

from sharedpointer.paint import geometry

W, H = 3072, 1536
X, Y = 174, 346
BOX = (X, Y, X + W, Y + H)
PARTS = ("radome", "canopy", "inlet", "wheels", "fin", "nozzle")
ZONES = dict(
    mast=(42, 18, 2988, 115),
    planform=(48, 208, 1416, 880),
    profile=(1506, 206, 1518, 390),
    front=(1506, 677, 735, 411),
    rear=(2288, 677, 736, 411),
    **{role: (48 + i * 500, 1168, 476, 278) for i, role in enumerate(PARTS)},
    legends=(0, 0, W, H),
)
COLORS = {
    "ink": (0, 0, 0),
    "mid": (127, 127, 127),
    "light": (195, 195, 195),
    "paper": (255, 255, 255),
    "blue": (0, 162, 232),
    "red": (237, 28, 36),
    "steel": (112, 146, 190),
    "ice": (153, 217, 234),
}
NAMES = {
    "planform": "整机俯视",
    "profile": "机身侧视",
    "front": "正前视",
    "rear": "正后视",
    "radome": "机鼻",
    "canopy": "座舱",
    "inlet": "进气口",
    "wheels": "起落架",
    "fin": "垂尾",
    "nozzle": "尾喷口",
    "mast": "刊头",
    "legends": "编目",
}


class Sheet(geometry.Sheet):
    palette = COLORS

    def __init__(self, role):
        self.role = role
        self.x, self.y, self.w, self.h = ZONES[role]
        self.ops = []


def validate(role, ops):
    if not isinstance(ops, list) or not 0 < len(ops) <= 4000:
        raise ValueError("invalid stroke count")
    left_edge, t, w, h = ZONES[role]
    n = 0
    for c, path in ops:
        if c not in COLORS or not isinstance(path, list) or not 1 <= len(path) <= 440:
            raise ValueError("invalid path")
        n += len(path)
        for x, y in path:
            if (
                type(x) is not int
                or type(y) is not int
                or not (left_edge <= x < left_edge + w and t <= y < t + h)
            ):
                raise ValueError(f"{role} outside its panel at {(x, y)}")
        if role == "legends":
            # Editorial work owns only the gutters. Reject line segments crossing another panel.
            for i, (x, y) in enumerate(path):
                u, v = path[max(i - 1, 0)]
                for other, (a, b, r, s) in ZONES.items():
                    if other == "legends":
                        continue
                    if max(x, u) < a or max(y, v) < b or min(x, u) >= a + r or min(y, v) >= b + s:
                        continue
                    raise ValueError(f"legend enters {other} near {(x, y)}")
    if n > 240000:
        raise ValueError("too many vertices")
    return n


def design(role, stage):
    import importlib

    sheet = Sheet(role)
    mod = importlib.import_module("sharedpointer.paint.atlas.artists." + role)
    getattr(mod, "stage" + str(stage))(sheet)
    validate(role, sheet.ops)
    return sheet.ops


def check(role):
    for stage in (1, 2):
        ops = design(role, stage)
        count = validate(role, ops)
        print(
            role,
            stage,
            "strokes",
            len(ops),
            "vertices",
            count,
            "colour changes",
            sum(i == 0 or op[0] != ops[i - 1][0] for i, op in enumerate(ops)),
        )


if __name__ == "__main__":
    check(sys.argv[1])
