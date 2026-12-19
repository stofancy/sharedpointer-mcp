"""Replay a verified shared Paint tape in a new blank document without starting an agent."""

import argparse
import secrets

from PIL import ImageChops

from sharedpointer.paint.atlas.execute import Record
from sharedpointer.paint.atlas.gateway import jobdir
from sharedpointer.paint.atlas.plate_audit import check
from sharedpointer.paint.atlas.repair import send
from sharedpointer.paint.atlas.scheduler import rows
from sharedpointer.paint.atlas.session import AtlasPen, check_layout
from sharedpointer.paint.atlas.spec import COLORS, H, W
from sharedpointer.paint.desktop import newdoc, read, write
from sharedpointer.paint.journal import UnexpectedInk, saved
from sharedpointer.paths import ATLAS as ROOT
from sharedpointer.winio import Lease, now


def repeat(base, strict=False):
    check(base)
    source = base / read(base / "result.json")["folder"]
    events = rows(source / "actions.jsonl")
    key = "Repeat12-" + secrets.token_hex(3)
    out = ROOT / "reproductions" / key
    with Lease() as lease:
        d = newdoc(key, folder_override=out, size=(W, H))
        print("Paint replay", out, flush=True)
        from sharedpointer.paint import layout

        d["layout"] = layout.configure(d, lease, (W, H), AtlasPen.pick, COLORS)
        pen = AtlasPen(d, lease)
        check_layout(pen.shot(), pen, True)
        rec = Record(pen, out, film=False)
        try:
            rec.begin()
            for a in events[1:-1]:
                if a["op"] == "visible":
                    if strict or rec.points >= 3200 or rec.strokes >= 88:
                        rec.sync()
                elif a["op"] == "lines":
                    rec.draw(
                        a["role"], a["stage"], a["request"], a["color"], a["paths"], a["agent_id"]
                    )
                    if pen.n == len(a["paths"]) or rec.points >= 4400 or rec.strokes >= 115:
                        rec.sync()
                elif a["op"] == "color":
                    # Journal.draw selects this colour just before its matching paths.
                    continue
                elif a["op"] == "retouch":
                    rec.sync()
                    if all(
                        rec.previous.getpixel(tuple(pt)) == COLORS[a["color"]] for pt in a["points"]
                    ):
                        continue
                    t = now()
                    send(pen, a["color"], a["points"])
                    rec.record(
                        "retouch",
                        t,
                        **{k: v for k, v in a.items() if k not in ("seq", "start", "end", "op")},
                    )
                    if pen.scaled:
                        pen.save()
                    rec.previous = pen.paper(pen.shot())
                else:
                    raise ValueError("unexpected operation")
            meta = rec.finish("J16.png")
        finally:
            rec.close()
    diff = ImageChops.difference(saved(source / "J16.png"), saved(out / "J16.png"))
    r, g, b = diff.split()
    count = sum(ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()[1:])
    comparison = dict(
        identical=not count,
        different_pixels=count,
        bbox=diff.getbbox(),
        seconds=meta["seconds"],
        strokes=pen.n,
    )
    write(out / "comparison.json", comparison)
    print(comparison)
    if count:
        raise UnexpectedInk("final result differs, kept both documents")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", required=True)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    base = jobdir(args.job)
    if args.verify_only:
        print(check(base))
    else:
        repeat(base, args.strict)
