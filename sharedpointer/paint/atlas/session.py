"""A real, isolated Paint document. Never reuse a user's existing document."""

import json
import sys
from pathlib import Path
from time import sleep

from sharedpointer.guards import require
from sharedpointer.paint import layout
from sharedpointer.paint.atlas.gateway import jobdir as folder
from sharedpointer.paint.atlas.scheduler import SCHEDULE_VERSION
from sharedpointer.paint.atlas.spec import BOX, COLORS, ZONES, H, W
from sharedpointer.paint.desktop import (
    activate_doc,
    active,
    find_doc,
    idle_start,
    newdoc,
    read,
    write,
)
from sharedpointer.paint.ink import PICK, Pen
from sharedpointer.paint.journal import rgbhash, saved
from sharedpointer.winio import Lease, foreground, guard


class AtlasPen(Pen):
    paper_box = BOX
    parking = (130, 940)
    pick = dict(PICK, steel=(1966, 170), ice=(1918, 170))
    colors = COLORS


def check_layout(im, pen, blank=False):
    x, y, a, b = pen.box
    require(im.size == (pen.t["width"], pen.t["height"]), "wrong area")
    require({c: im.getpixel(pt) for c, pt in pen.pick.items()} == pen.colors, "palette changed")
    require(im.getpixel(pen.pencil) == (238, 206, 130), "wrong pencil location")
    require(
        all(
            im.getpixel(q) != (255, 255, 255)
            for q in [(x - 1, y + 70), (a, b - 70), (x + 70, b), (a - 70, y - 1)]
        ),
        "unexpected borders",
    )
    if blank:
        white = im.crop(pen.box)
        if white.getextrema() != ((255, 255),) * 3:
            import itertools

            for label, n, coord in [
                ("x", im.width, lambda i: (i, 1100)),
                ("y", im.height, lambda i: (1710, i)),
            ]:
                pos = 0
                for val, band in itertools.groupby(
                    range(n), lambda i: im.getpixel(coord(i)) == (255, 255, 255)
                ):
                    length = sum(1 for _ in band)
                    if val and length > 80:
                        print(label, pos, pos + length, length, flush=True)
                    pos += length
            raise RuntimeError("unexpected paper location")


def open_document(job):
    base = folder(job)
    with Lease() as lease:
        state = newdoc(job, folder_override=base / "document", size=(W, H))
        state["layout"] = layout.configure(state, lease, (W, H), AtlasPen.pick, COLORS)
        write(base / "document" / "window.json", state)
        pen = AtlasPen(state, lease)
        im = pen.shot()
        check_layout(im, pen, True)
        paper = pen.paper(im)
        paper.save(base / "round-0.png")
        write(
            base / "initial.json",
            dict(
                job=job,
                schedule_version=SCHEDULE_VERSION,
                pid=pen.t["pid"],
                hwnd=pen.t["hwnd"],
                box=pen.box,
                layout=pen.layout,
                pixels=rgbhash(paper),
                roles=list(ZONES),
            ),
        )
        print("READY", job, pen.t["hwnd"], pen.t["pid"], pen.box, flush=True)


def attach(base, lease):
    meta = read(base / "initial.json")
    state = read(base / "document" / "window.json")
    name = Path(state["file"])
    require(
        name.resolve().parent == (base / "document").resolve()
        and name.name.startswith("J16-" + base.name + "-"),
        "document name mismatch",
    )
    h = state["target"]["hwnd"]
    require(
        h == meta["hwnd"] and find_doc(name) == h, "inconsistent or absent original Paint window"
    )
    idle_start()
    if foreground() != h:
        activate_doc(name, h)
    sleep(0.45)
    a = active(name.stem)
    require(a["hwnd"] == h and a["pid"] == meta["pid"], "not the same instance")
    guard(a)
    if "layout" in state:
        expected = layout.describe(
            saved(base / "document" / "start.png"), a, (W, H), AtlasPen.pick, COLORS
        )
        require(
            json.loads(json.dumps(expected)) == state["layout"] == meta["layout"]
            and list(expected["box"]) == meta["box"],
            "window calibration changed",
        )
    pen = AtlasPen(state, lease)
    pen.park()
    frame = pen.shot()
    check_layout(frame, pen)
    return pen, frame


if __name__ == "__main__":
    open_document(sys.argv[1])
