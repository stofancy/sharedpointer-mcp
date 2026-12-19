"""Map paper pixels to the actual foreground Paint client. No display setting changes."""

import math
import time
from pathlib import Path

from PIL import Image, ImageChops

from sharedpointer.guards import require

WHITE = (255, 255, 255)


def extent(im):
    w, h = im.size
    x = w // 2 + 97
    y = h // 2 + 47
    a = im.load()
    require(a[x, y] == WHITE, "paint sheet is not blank or not centered")
    left_edge = x
    r = x
    t = y
    b = y
    while left_edge and a[left_edge - 1, y] == WHITE:
        left_edge -= 1
    while r < w and a[r, y] == WHITE:
        r += 1
    while t and a[x, t - 1] == WHITE:
        t -= 1
    while b < h and a[x, b] == WHITE:
        b += 1
    require(0 < left_edge < r < w and 0 < t < b < h, "paper is clipped or not visible")
    require(
        im.crop((left_edge, t, r, b)).getextrema() == ((255, 255),) * 3,
        "the new document is not blank",
    )
    return left_edge, t, r, b


def controls(im, dpi, palette, colors):
    scale = dpi / 192.0

    def pt(x, y):
        return round(x * scale), round(y * scale)

    pick = {k: pt(*xy) for k, xy in palette.items()}
    require(
        all(im.getpixel(pos) == colors[c] for c, pos in pick.items()),
        "Paint palette not found at this DPI",
    )
    pencil = pt(523, 130)
    require(im.getpixel(pencil) == (238, 206, 130), "Paint pencil not found at this DPI")
    x, y = pt(366, 38)
    require(
        all(
            any(
                min(im.getpixel((x + sign * i, y))) >= 185
                for i in range(round(10 * scale), round(17 * scale) + 1)
            )
            for sign in (-1, 1)
        ),
        "Save icon not found",
    )
    return dict(
        dpi=dpi,
        client=im.size,
        pick=pick,
        pencil=pencil,
        well=pt(1510, 132),
        save=pt(366, 38),
        pencil_edge=pt(491, 130),
        park=(round(130 * scale), im.height // 2),
    )


def ready(im, edge):
    x, y = edge
    # A fractional display scale may put the two-pixel highlight between columns.
    return any(
        b > 150 and b - r > 55 and g - r > 32
        for r, g, b in [im.getpixel((x + i, y)) for i in range(-4, 5)]
    )


def describe(im, t, size, palette, colors):
    require(im.size == (t["width"], t["height"]), "client changed")
    layout = controls(im, t["dpi"], palette, colors)
    left_edge, y, r, b = extent(im)
    if (r - left_edge, b - y) == size:
        layout.update(box=(left_edge, y, r, b), origin=(left_edge, y), ratio=1.0, zoom=100)
    elif (t["dpi"], size, r - left_edge, b - y) == (216, (3072, 1536), 4298, 2149):
        # 225% screen, 140% Paint. WinUI rounds the view scale to 0.622
        # device-independent pixels. The fractional origin was cross-checked
        # against Paint's own readout, including the opposite paper corners.
        layout.update(
            box=(left_edge, y, r, b), origin=(left_edge - 0.534, y - 0.194), ratio=1.3995, zoom=140
        )
    else:
        raise RuntimeError(
            f"Unsupported paper scale: {r - left_edge} x {b - y} visible for {size[0]} x {size[1]} pixels at {t['dpi']} DPI"
        )
    return layout


def configure(state, lease, size, palette, colors):
    from sharedpointer import foreground as ft
    from sharedpointer.winio import (
        Capture,
        Gesture,
        Writer,
        cursor,
        emit_mouse,
        guard,
        unlocked_mouse,
    )

    t = state["target"]
    f = Path(state["folder"]) / "start.png"
    with Image.open(f) as opened:
        im = opened.convert("RGB")
    controls(im, t["dpi"], palette, colors)
    rect = extent(im)
    dims = rect[2] - rect[0], rect[3] - rect[1]
    if (t["dpi"], size, dims) == (216, (3072, 1536), (3067, 1533)):
        # At 100% on this screen some source pixels cannot be hit. Only zoom
        # the newly opened, verified blank document. Never change Windows DPI.
        x, y = im.width - 45, im.height - 42
        require(
            im.width >= 4700 and im.height >= 2740, "not enough space to show the whole 140% page"
        )
        require(
            all(
                im.getpixel((x + dx, y + dy))[2] > 150
                for dx, dy in ((-14, 0), (-4, 0), (0, -15), (0, -3), (0, 6))
            ),
            "Paint zoom-in icon not confirmed",
        )
        guard(t)
        w = Writer(t, lease)
        initial = cursor()
        for _ in range(4):
            require(math.dist(cursor(), lease.last or initial) < 12, "user cursor moved")
            w.mouse(Gesture((x, y), (x, y)))
            time.sleep(0.22)
        guard(t)
        require(unlocked_mouse() and math.dist(cursor(), lease.last) < 12, "user cursor moved")
        park = (146, im.height // 2)
        require(ft.same(t, *park), "parking point blocked")
        emit_mouse(w.absolute(park))
        lease.last = (t["x"] + park[0], t["y"] + park[1])
        time.sleep(0.38)
        with Capture(t) as cap:
            im = cap.grab()
        layout = describe(im, t, size, palette, colors)
        require(layout["zoom"] == 140, "Paint did not enter the calibrated zoom level")
        # Keep the actual display sample from both sides of calibration.
        f.rename(f.with_name("before-zoom.png"))
        im.save(f, compress_level=2)
        return layout
    return describe(im, t, size, palette, colors)


def point(layout, x, y):
    a, b = layout["origin"]
    s = layout["ratio"]
    if s == 1:
        return int(a) + x, int(b) + y
    u, v = round(a + (x + 0.5) * s), round(b + (y + 0.5) * s)
    left_edge, t, r, d = layout["box"]
    require(
        left_edge <= u < r and t <= v < d,
        "requested pixel falls on the Paint resize border at current zoom",
    )
    return u, v


def proof(frame, box, paper):
    """The zoomed window is resampled by Paint. Check its overall geometry,
    then use the document Paint saved for exact submitted-point checks."""
    view = frame.crop(box)
    if view.size == paper.size:
        require(
            ImageChops.difference(view, paper).getbbox() is None,
            "saved paper differs from the visible page",
        )
        return 0
    sample = (96, 48)
    err = ImageChops.difference(
        view.resize(sample, Image.Resampling.BOX), paper.resize(sample, Image.Resampling.BOX)
    )
    peak = max(b for a, b in err.getextrema())
    require(peak <= 28, f"zoomed display does not match the saved page (block error {peak})")
    return peak
