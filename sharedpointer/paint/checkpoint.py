"""Seal an interrupted, still-visible canvas before a new MCP request can resume it."""

import json
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

from sharedpointer.guards import require
from sharedpointer.paint.desktop import current, idle_start, read, write
from sharedpointer.paint.geometry import ZONES, validate
from sharedpointer.paint.ink import PENCIL, PICK, RGB, Pen
from sharedpointer.paint.journal import Journal, digest, rgbhash, saved
from sharedpointer.paint.port import room
from sharedpointer.winio import Lease, now


def last_prefix(folder):
    events = [
        json.loads(x) for x in (folder / "actions.jsonl").read_text(encoding="utf8").splitlines()
    ]
    require(
        events and events[0]["op"] == "prepare" and not any(e["op"] == "save" for e in events),
        "not a partial recording",
    )
    require(all(x["seq"] == i for i, x in enumerate(events)), "non-contiguous recording")
    return events


def verify_selection(p, im, color):
    require(im.getpixel((491, 130))[2] > 150, "pencil not selected")
    require(im.getpixel((1510, 132)) == RGB[color], "other ink selected")
    require({k: im.getpixel(v) for k, v in PICK.items()} == RGB, "palette changed")
    require(im.getpixel(PENCIL) == (238, 206, 130), "wrong UI")


def seal(job):
    base = room(job)
    require(not (base / "checkpoint.json").exists(), "already sealed")
    events = last_prefix(base)
    log = [json.loads(s) for s in (base / "broker.jsonl").read_text(encoding="utf8").splitlines()]
    require(log[-1]["event"] == "aborted", "job not interrupted")
    start = log[0]
    require(start["event"] == "opened", "unknown window")
    d, t = current()
    require(
        d["label"] == job and t["hwnd"] == start["hwnd"] and t["pid"] == start["pid"],
        "different document",
    )
    with Lease() as lease:
        p = Pen(d, lease)
        p.park()
        time.sleep(0.25)
        frame = p.shot()
        ev = next(e for e in reversed(events) if e["op"] == "lines")
        verify_selection(p, frame, ev["color"])
        paper = frame.crop(p.box)
        pts = [pt for path in ev["paths"] for pt in path]
        require(
            all(paper.getpixel(tuple(pt)) == RGB[ev["color"]] for pt in pts),
            "last batch not confirmed",
        )
        f = p.save()
        require(rgbhash(paper) == rgbhash(saved(f)), "partial save mismatch")
        shutil.copyfile(f, base / "partial.png")
        counts = Counter()
        for e in events:
            if e["op"] == "lines":
                counts[e["role"]] += len(e["paths"])
        receipt = dict(
            hwnd=t["hwnd"],
            pid=t["pid"],
            job=job,
            sequence=digest(events),
            color=ev["color"],
            pixels=rgbhash(paper),
            strokes=dict(counts),
            total=sum(counts.values()),
        )
        write(base / "checkpoint.json", receipt)
        print(receipt, flush=True)


def check_source(src):
    events = last_prefix(src)
    m = read(src / "checkpoint.json")
    require(
        digest(events) == m["sequence"] and rgbhash(saved(src / "partial.png")) == m["pixels"],
        "checkpoint changed",
    )
    old = [
        json.loads(line) for line in (src / "broker.jsonl").read_text(encoding="utf8").splitlines()
    ]
    requests = {e["role"]: e for e in old if e["event"] == "accepted"}
    require(
        set(requests) == set(ZONES) and all(e["stage"] == 1 for e in requests.values()),
        "need all first-stage requests",
    )
    prefix = {}
    for role in ZONES:
        req = requests[role]
        ops = read(src / "transport" / role / (req["request"] + ".read"))["args"]["strokes"]
        validate(role, ops)
        require(digest(ops) == req["digest"], "original request changed")
        groups = [e for e in events if e["op"] == "lines" and e["role"] == role]
        flattened = [[e["color"], pts] for e in groups for pts in e["paths"]]
        require(
            len(flattened) == m["strokes"][role] and flattened == ops[: len(flattened)],
            "unexpected prior input",
        )
        require(
            len(flattened) < len(ops) and all(e["request"] == req["request"] for e in groups),
            "can resume only an incomplete first phase",
        )
        prefix[role] = dict(previous=req["request"], offset=len(flattened), digest=req["digest"])
    return m, events, prefix


def attach(src, root, lease):
    meta, events, prefix = check_source(src)
    d, t = current()
    require(
        d["label"] == meta["job"] and meta["hwnd"] == t["hwnd"] and meta["pid"] == t["pid"],
        "not original window",
    )
    p = Pen(d, lease)
    p.park()
    time.sleep(0.18)
    screen = p.shot()
    verify_selection(p, screen, meta["color"])
    require(
        rgbhash(screen.crop(p.box)) == meta["pixels"]
        and rgbhash(saved(Path(d["file"]))) == meta["pixels"],
        "canvas changed since interruption",
    )
    p.col = meta["color"]
    p.n = meta["total"]
    rec = Journal(p, root)
    for e in events:
        print(json.dumps(e, separators=(",", ":")), file=rec.log)
    rec.n = len(events)
    shift = events[-1]["end"] + 0.5
    rec.first = now() - shift
    prior = [json.loads(x) for x in (src / "frames.jsonl").read_text(encoding="utf8").splitlines()]
    for frame in prior:
        f = f"film/{rec.frame:05}.jpg"
        require(frame["file"] == f, "bad frame name")
        shutil.copyfile(src / f, root / f)
        print(json.dumps(frame), file=rec.images)
        rec.frame += 1
    rec.screenshot(True)
    write(
        root / "resumed.json",
        dict(
            source=meta["job"], checkpoint=meta, prefix=prefix, count=rec.n, previous_seconds=shift
        ),
    )
    return p, rec, prefix


if __name__ == "__main__":
    idle_start()
    seal(sys.argv[1])
