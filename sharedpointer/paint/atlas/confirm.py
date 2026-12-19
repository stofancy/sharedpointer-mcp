"""Select exact, unobscured path vertices as screen preconditions across all recent colours."""

from PIL import Image, ImageDraw


def anchors(groups, colors, size):
    blocked = Image.new("L", size, 0)
    draw = ImageDraw.Draw(blocked)
    flags = blocked.load()
    known = {}
    for c, paths in reversed(groups):
        for path in paths:
            points = [tuple(pt) for pt in path]
            for pt in points:
                if not flags[pt]:
                    known[pt] = colors[c]
            if len(points) > 1:
                draw.line(points, fill=255, width=5, joint="curve")
            for x, y in (points[0], points[-1]):
                draw.rectangle((x - 2, y - 2, x + 2, y + 2), fill=255)
    return known


def misses(im, points):
    data = im.load()
    return [(x, y) for (x, y), color in points.items() if data[x, y] != color]


def missing_runs(logical, paper, colors):
    """Only exact pen vertices and horizontal / vertical grid points are eligible.
    Diagonal rounding is left to Paint. Mask any later stroke within two pixels.
    """
    data = paper.load()
    blocked = Image.new("L", paper.size, 0)
    flags = blocked.load()
    mask = ImageDraw.Draw(blocked)
    absent = {}
    for index in reversed(range(len(logical))):
        role, stage, request, c, path = logical[index]
        expected = colors[c]
        points = [tuple(pt) for pt in path]
        u, v = points[0]
        for x, y in points:
            if not flags[x, y] and data[x, y] != expected:
                absent[x, y] = index
            if v == y and x != u:
                for a in range(min(u, x) + 1, max(u, x)):
                    if not flags[a, y] and data[a, y] != expected:
                        absent[a, y] = index
            elif u == x:
                for b in range(min(v, y) + 1, max(v, y)):
                    if not flags[x, b] and data[x, b] != expected:
                        absent[x, b] = index
            u, v = x, y
        if len(points) > 1:
            mask.line(points, fill=255, width=5, joint="curve")
        for x, y in (points[0], points[-1]):
            mask.rectangle((x - 2, y - 2, x + 2, y + 2), fill=255)
    runs = []
    for (x, y), index in sorted(absent.items(), key=lambda pair: (pair[1], pair[0][1], pair[0][0])):
        if runs and runs[-1][0] == index and runs[-1][1][-1] == [x - 1, y]:
            runs[-1][1].append([x, y])
        else:
            runs.append((index, [[x, y]]))
    return runs
