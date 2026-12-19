"""Record complete Paint operations and replay them without loading any agent or design."""

import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from sharedpointer.channel import ROLE
from sharedpointer.guards import require
from sharedpointer.paint import layout
from sharedpointer.paint.desktop import HEIGHT, WIDTH, newdoc, read, write
from sharedpointer.paint.geometry import PALETTE, ZONES, validate
from sharedpointer.paint.ink import RGB, Pen
from sharedpointer.winio import Lease, now


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf8")).hexdigest()


def rgbhash(image):
    return sha256(image.convert("RGB").tobytes()).hexdigest()


def saved(path):
    with Image.open(path) as im:
        return im.convert("RGB")


class UnexpectedInk(RuntimeError):
    """Stop before saving if the visible canvas changed away from the sent paths."""


def unexpected_ink(before, after, paths):
    # Mask only the diagnostic RGB difference, never the document or capture.
    # A narrow band permits the two rasterizers to round diagonals differently.
    delta = ImageChops.difference(before, after)
    mask = ImageDraw.Draw(delta)
    for path in paths:
        points = [tuple(p) for p in path]
        if len(points) > 1:
            mask.line(points, fill=0, width=5, joint="curve")
        for x, y in (points[0], points[-1]):
            mask.rectangle((x - 2, y - 2, x + 2, y + 2), fill=0)
    box = delta.getbbox()
    if not box:
        return None
    r, g, b = delta.crop(box).split()
    return dict(
        bbox=box,
        outside_pixels=sum(ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()[1:]),
    )


class Journal:
    def __init__(self, p, root, film=True, monitor=False):
        self.p = p
        self.root = root
        self.first = now()
        self.log = (root / "actions.jsonl").open("x", encoding="utf8", buffering=1)
        self.n = 0
        self.film = film
        self.frame = 0
        self.prev = 0
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.jobs = []
        self.points = 0
        self.strokes = 0
        self.probe = None
        self.size = getattr(p, "size", (WIDTH, HEIGHT))
        self.colors = getattr(p, "colors", RGB)
        self.previous = Image.new("RGB", self.size, "white") if monitor else None
        self.pending = []
        if film:
            (root / "film").mkdir()
            self.images = (root / "frames.jsonl").open("x", encoding="utf8", buffering=1)

    def record(self, op, t, **kw):
        e = dict(
            seq=self.n,
            op=op,
            start=round(t - self.first, 6),
            end=round(now() - self.first, 6),
            **kw,
        )
        self.n += 1
        print(json.dumps(e, separators=(",", ":")), file=self.log)

    def screenshot(self, force=False, frame=None):
        if not self.film or not force and now() - self.prev < 0.41:
            return
        ts = now()
        im = frame if frame is not None else self.p.shot()
        name = f"film/{self.frame:05}.jpg"
        self.jobs.append(self.pool.submit(im.save, self.root / name, quality=93, subsampling=0))
        print(
            json.dumps(
                dict(frame=self.frame, file=name, t=round(ts - self.first, 6), count=self.n)
            ),
            file=self.images,
        )
        self.prev = ts
        self.frame += 1

    def begin(self):
        self.screenshot(True)
        t = now()
        self.p.prepare()
        view = {"view": self.p.layout} if getattr(self.p, "layout", None) else {}
        self.record(
            "prepare", t, canvas=list(self.size), palette=self.colors, box=self.p.box, **view
        )

    def draw(self, role, stage, request, c, paths, agent_id=None):
        identity = {} if agent_id is None else dict(agent_id=agent_id)
        if self.p.col != c:
            t = now()
            self.p.colour(c, 0.012)
            self.record("color", t, role=role, stage=stage, color=c, **identity)
        t = now()
        self.p.draw(paths)
        self.record(
            "lines", t, role=role, stage=stage, request=request, color=c, paths=paths, **identity
        )
        if getattr(self.p, "live", None):
            self.p.live.sent(agent_id or role, request, self.p.points(paths))
        self.points += sum(len(p) for p in paths)
        self.strokes += len(paths)
        if self.previous is not None:
            self.pending.extend(paths)
        self.probe = (c, paths)

    def full(self):
        return self.points >= 1250 or self.strokes >= 46

    def feedback(self):
        c, paths = self.probe
        return {tuple(pt): self.colors[c] for path in paths for pt in path}

    def sync(self):
        """Yield to Paint until its last submitted batch is actually visible."""
        if self.probe is None:
            return
        c, paths = self.probe
        t = now()
        self.p.park()
        scaled = getattr(self.p, "scaled", False)
        if scaled:
            self.p.save()
        left_edge, top, _, _ = self.p.box
        pts = (
            self.feedback()
            if scaled
            else {(x + left_edge, y + top): col for (x, y), col in self.feedback().items()}
        )
        while True:
            im = self.p.shot()
            observed = self.p.paper(im) if scaled else im
            missed = sum(observed.getpixel(pt) != col for pt, col in pts.items())
            if not missed:
                break
            if scaled or now() - t > 14:
                im.save(self.root / "unconfirmed.png")
                raise RuntimeError(f"Paint has not shown {missed}/{len(pts)} anchor points")
            time.sleep(0.11)
        if self.previous is not None:
            current = observed if scaled else im.crop(self.p.box)
            issue = unexpected_ink(self.previous, current, self.pending)
            if issue:
                issue.update(first_stroke=self.p.n - len(self.pending) + 1, last_stroke=self.p.n)
                write(self.root / "unexpected.json", issue)
                current.save(self.root / "unexpected.png")
                raise UnexpectedInk(
                    f"Unplanned pixels after stroke {self.p.n}. Stopped before save. See {self.root}"
                )
            self.previous = current
            self.pending.clear()
        self.record("visible", t, points=len(pts), color=c)
        self.screenshot(frame=im)
        self.probe = None
        self.points = self.strokes = 0

    def finish(self, name):
        self.sync()
        t = now()
        path = self.p.save()
        self.record("save", t)
        im = saved(path)
        self.screenshot(True)
        screen = self.p.shot()
        screen.save(self.root / "paint.png", compress_level=2)
        if getattr(self.p, "scaled", False):
            layout.proof(screen, self.p.box, im)
        else:
            require(
                rgbhash(screen.crop(self.p.box)) == rgbhash(im),
                "document does not match the visible paper",
            )
        require(not (self.root / name).exists(), "not overwriting an existing result")
        shutil.copyfile(path, self.root / name)
        self.log.flush()
        sums = dict(
            version=1,
            app="mspaint.exe",
            width=self.size[0],
            height=self.size[1],
            pixels=rgbhash(im),
            png=sha256(path.read_bytes()).hexdigest(),
            actions=sha256((self.root / "actions.jsonl").read_bytes()).hexdigest(),
            document=name,
            count=self.n,
            strokes=self.p.n,
            seconds=round(now() - self.first, 3),
        )
        write(self.root / "manifest.json", sums)
        return sums

    def close(self):
        self.log.close()
        if self.film:
            self.images.close()
        self.pool.shutdown()
        for j in self.jobs:
            j.result()


def check(root):
    m = read(root / "manifest.json")
    tape = root / "actions.jsonl"
    require(
        m["version"] == 1
        and m["app"] == "mspaint.exe"
        and (m["width"], m["height"]) == (WIDTH, HEIGHT),
        "wrong document type",
    )
    require(
        tape.stat().st_size < 30_000_000 and sha256(tape.read_bytes()).hexdigest() == m["actions"],
        "recording changed",
    )
    actions = [json.loads(x) for x in tape.read_text(encoding="utf8").splitlines()]
    require(2 < len(actions) == m["count"] and len(actions) <= 20000, "wrong action count")
    require(actions[0]["op"] == "prepare" and actions[-1]["op"] == "save", "incomplete recording")
    require(
        actions[0]["canvas"] == [WIDTH, HEIGHT] and actions[0]["box"] == [430, 394, 2990, 1834],
        "wrong calibration",
    )
    c = "ink"
    last = 0
    n = 0
    for i, a in enumerate(actions):
        require(i == a["seq"] and last <= a["start"] <= a["end"] < 3600, "invalid time or sequence")
        last = a["end"]
        if i in (0, len(actions) - 1):
            continue
        if a["op"] == "visible":
            require(a["color"] == c and 0 < a["points"] <= 760, "invalid observation checkpoint")
            continue
        require(
            a["role"] in ZONES and a["stage"] in (1, 2) and a["color"] in PALETTE,
            "invalid color or operator",
        )
        if "agent_id" in a:
            require(
                isinstance(a["agent_id"], str) and ROLE.fullmatch(a["agent_id"]), "invalid agent ID"
            )
        if a["op"] == "color":
            c = a["color"]
        elif a["op"] == "lines":
            require(a["color"] == c and 1 <= len(a["paths"]) <= 22, "unexpected batch")
            require(validate(a["role"], [[c, p] for p in a["paths"]]) <= 760, "batch too large")
            n += len(a["paths"])
        else:
            raise ValueError("unsupported recorded operation")
    require(0 < n == m["strokes"] <= 40000, "missing strokes")
    return m, actions


def repeat(source, original_timing=False, film=False, strict=False):
    m, actions = check(source)
    with Lease() as lease:
        d = newdoc("replay")
        out = Path(d["folder"])
        print("Playback", out, flush=True)
        p = Pen(d, lease)
        rec = Journal(p, out, film, monitor=True)
        try:
            rec.begin()
            zero = rec.first
            for a in actions[1:-1]:
                if original_timing:
                    while now() - zero < a["start"]:
                        p.check()
                        time.sleep(0.002)
                if a["op"] == "visible":
                    # Visual receipts are not mouse actions. In unattended playback there are
                    # no agent turns to acknowledge, so avoid their individual waits.
                    if strict or rec.points >= 2800 or rec.strokes >= 85:
                        rec.sync()
                elif a["op"] == "color":
                    t = now()
                    p.colour(a["color"], 0.012 if strict else 0.0)
                    identity = {"agent_id": a["agent_id"]} if "agent_id" in a else {}
                    rec.record(
                        "color", t, role=a["role"], stage=a["stage"], color=a["color"], **identity
                    )
                else:
                    rec.draw(
                        a["role"],
                        a["stage"],
                        a["request"],
                        a["color"],
                        a["paths"],
                        a.get("agent_id"),
                    )
                    if not strict and (a["seq"] == 1 or rec.points >= 3500 or rec.strokes >= 110):
                        rec.sync()
            saved_meta = rec.finish("J16-replayed.png")
        finally:
            rec.close()
    equal = saved_meta["pixels"] == m["pixels"]
    compare = dict(
        expected=m["pixels"],
        actual=saved_meta["pixels"],
        identical=equal,
        compared_pixels=WIDTH * HEIGHT,
        strokes=p.n,
        timing="original" if original_timing else "compact",
        replay_seconds=saved_meta["seconds"],
        original_seconds=m["seconds"],
    )
    reference = source / "J16.png"
    if reference.is_file():
        diff = ImageChops.difference(saved(reference), saved(out / "J16-replayed.png"))
        r, g, b = diff.split()
        h = ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()
        compare.update(different_pixels=sum(h[1:]), bbox=diff.getbbox())
    write(out / "comparison.json", compare)
    print(compare, flush=True)
    if not equal:
        raise UnexpectedInk("different pixels after playback; output retained for inspection")
    return out
