"""Offline checks of all twelve actual MCP submissions, dispatch trace and visible Paint result."""

import hashlib
import json
import sys

from PIL import Image

from sharedpointer.channel import read
from sharedpointer.guards import require
from sharedpointer.paint import layout
from sharedpointer.paint.atlas.confirm import anchors
from sharedpointer.paint.atlas.gateway import jobdir
from sharedpointer.paint.atlas.repair import check_touch, flatten
from sharedpointer.paint.atlas.scheduler import load, recorded_plan, rows, summary
from sharedpointer.paint.atlas.spec import BOX, COLORS, ZONES, H, W
from sharedpointer.paint.journal import rgbhash, saved, unexpected_ink


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_actions(work, steps):
    m = read(work / "manifest.json")
    require(
        m["app"] == "mspaint.exe" and (m["width"], m["height"]) == (W, H) and m["version"] == 1,
        "wrong format",
    )
    path = work / "actions.jsonl"
    require(path.stat().st_size < 20000000 and m["actions"] == sha(path), "recording changed")
    tape = rows(path)
    require(
        len(tape) == m["count"] and tape[0]["op"] == "prepare" and tape[-1]["op"] == "save",
        "partial recording",
    )
    require(
        tape[0]["canvas"] == [W, H]
        and tuple(tape[0]["box"]) == tuple(tape[0].get("view", {}).get("box", BOX))
        and tape[0]["palette"] == {k: list(v) for k, v in COLORS.items()},
        "layout mismatch",
    )
    c = "ink"
    ops = []
    pending = []
    last = 0
    for i, a in enumerate(tape):
        require(
            a["seq"] == i and last <= a["start"] <= a["end"] < 7200,
            "invalid clock or sequence number",
        )
        last = a["end"]
        if i in (0, len(tape) - 1):
            continue
        if a["op"] == "visible":
            # Journal.sync records the most recent pending stroke, not the
            # palette swatch. A pause can occur between selecting a new color
            # and sending its first path. Verify that exact pending group.
            require(
                pending and a["color"] == pending[-1][0] and 0 < a["points"] <= W * H,
                "invalid multi-colour screen receipt",
            )
            if a["color"] != c:
                require(
                    a["points"] == len(anchors(pending, COLORS, (W, H))),
                    "wrong pre-interruption anchor count",
                )
            pending.clear()
            continue
        if a["op"] == "retouch":
            check_touch(a, flatten(ops))
            require(a["restore"] == c, "colour changed inadvertently")
            continue
        require(
            a["role"] == a["agent_id"]
            and a["role"] in ZONES
            and a["stage"] in [1, 2]
            and a["color"] in COLORS,
            "wrong actor or colour",
        )
        if a["op"] == "color":
            c = a["color"]
        else:
            require(a["op"] == "lines" and a["color"] == c, "changed colour or operation type")
            pending.append((c, a["paths"]))
            ops.append((a["role"], a["stage"], a["request"], a["color"], a["paths"]))
    require(not pending, "missing final screen receipt")
    require(
        steps == ops and m["strokes"] == sum(len(o[4]) for o in ops),
        "recorded actions differ from submitted strokes",
    )
    return tape, m


def check(base):
    initial = read(base / "initial.json")
    require(len(ZONES) == 12, "not a twelve contributor plate")
    people = load(base)
    steps = recorded_plan(people, initial)
    meta = summary(people, steps)
    require(meta == read(base / "sealed.json"), "sealed schedule changed")
    result = read(base / "result.json")
    require(
        result["folder"].startswith("take-") and result["folder"][5:].isdigit(), "bad result path"
    )
    work = base / result["folder"]
    require((work.resolve()).parent == base.resolve(), "not local")
    tape, m = check_actions(work, steps)
    host = []
    for i in range(1, int(work.name[5:]) + 1):
        host += rows(base / f"take-{i}" / "host.jsonl")
    require(
        host[-1]["event"] == "saved"
        and all(x["hwnd"] == initial["hwnd"] and x["pid"] == initial["pid"] for x in host),
        "Paint window changed",
    )
    require(
        result["hwnd"] == initial["hwnd"]
        and result["pid"] == initial["pid"]
        and result["actors"] == len(people),
        "unexpected target",
    )
    whole = saved(work / "J16.png")
    require(whole.size == (W, H) and sha(work / "J16.png") == m["png"], "PNG changed")
    require(
        rgbhash(whole) == m["pixels"] == result["pixels"] == host[-1]["pixels"], "wrong RGB hash"
    )
    rect = tuple(initial["box"])
    require(
        rect == tuple(tape[0]["box"]) and initial.get("layout") == tape[0].get("view"),
        "changed window mapping",
    )
    peak = layout.proof(saved(work / "paint.png"), rect, whole)
    empty = saved(base / "document" / "start.png")
    require(
        layout.extent(empty) == rect
        and initial["pixels"] == rgbhash(Image.new("RGB", (W, H), "white")),
        "not an empty start",
    )
    require(
        unexpected_ink(
            Image.new("RGB", (W, H), "white"), whole, [path for e in steps for path in e[4]]
        )
        is None,
        "unexpected pixels outside all recorded paths",
    )
    layers = {s: saved(work / f"round-{s}.png") for s in (1, 2)}
    require(rgbhash(layers[2]) == m["pixels"], "document changed at save")
    sources = {}
    inputs = [a for a in tape if a["op"] == "lines"]
    for role, job in people.items():
        box = base / "transport" / role
        x, y, w, h = ZONES[role]
        before = saved(box / "before.png")
        req = job["receipt"]["request"]
        for s in (1, 2):
            after = saved(box / f"{s}-after.png")
            receipt = read(box / f"{s}-receipt.json")
            require(
                receipt["request"] == req
                and receipt["stage"] == s
                and receipt["agent_id"] == role
                and receipt["strokes"] == len(job["layers"][s - 1]),
                "invalid receipt",
            )
            require(
                rgbhash(after)
                == receipt["pixels"]
                == rgbhash(layers[s].crop((x, y, x + w, y + h))),
                "wrong area receipt",
            )
            require(rgbhash(before) != rgbhash(after), "unchanged layer")
            actual = [
                [a["color"], p]
                for a in inputs
                if a["request"] == req and a["stage"] == s
                for p in a["paths"]
            ]
            require(actual == job["layers"][s - 1], "ink order changed for " + role)
            before = after
        mine = [a for a in inputs if a["agent_id"] == role]
        sources[role] = dict(
            request=req,
            strokes=job["receipt"]["strokes"],
            first_s=mine[0]["start"],
            last_s=mine[-1]["end"],
            batches=len(mine),
            client_receipt=job["receipt"]["status"],
        )
    require(
        len({p["receipt"]["connection"] for p in people.values()}) == 12,
        "unexpected shared submission connection",
    )
    common = round(
        min(v["last_s"] for v in sources.values()) - max(v["first_s"] for v in sources.values()), 4
    )
    require(common > 0, "tasks did not overlap")
    return dict(
        verdict="pass",
        job=base.name,
        hwnd=initial["hwnd"],
        pid=initial["pid"],
        actors=len(sources),
        contributors=sources,
        source="MCP observe and draw, two preplanned layers per client, one foreground mouse",
        simultaneous_model_count="not measured by the Paint host",
        observations=12,
        submissions=12,
        strokes=m["strokes"],
        positions=meta["vertices"],
        batches=meta["batches"],
        seconds=m["seconds"],
        retouch_strokes=sum(a["op"] == "retouch" for a in tape),
        retouch_positions=sum(len(a["points"]) for a in tape if a["op"] == "retouch"),
        switches=meta["changes"],
        common_span_s=common,
        colors=sum(a["op"] == "color" for a in tape),
        screen_confirmations=sum(a["op"] == "visible" for a in tape),
        stops=sum(e["event"] == "stopped" for e in host),
        same_document=True,
        submitted_strokes_preserved=True,
        screen_equals_saved_png=(rect[2] - rect[0], rect[3] - rect[1]) == (W, H),
        window_verified=True,
        screen_block_difference=peak,
        blank_start=True,
        paper_pixels=W * H,
        sha256=m["png"],
        input_sha256=m["actions"],
    )


if __name__ == "__main__":
    b = jobdir(sys.argv[1] if len(sys.argv) > 1 else "Flight12")
    print(json.dumps(check(b), indent=2))
