"""Dispatch a sealed set of MCP jobs to the single originally observed Microsoft Paint document."""

import argparse
import json
import shutil
import time
from contextlib import ExitStack

from sharedpointer.channel import atomic
from sharedpointer.guards import require
from sharedpointer.live import rendering
from sharedpointer.paint import layout
from sharedpointer.paint.atlas.confirm import anchors, misses
from sharedpointer.paint.atlas.gateway import jobdir as folder
from sharedpointer.paint.atlas.gateway import save_once
from sharedpointer.paint.atlas.repair import flatten, mend
from sharedpointer.paint.atlas.scheduler import load, rows, seal
from sharedpointer.paint.atlas.session import attach
from sharedpointer.paint.atlas.spec import COLORS, ZONES
from sharedpointer.paint.atlas.witness import Witness
from sharedpointer.paint.desktop import read, write
from sharedpointer.paint.journal import (
    Journal,
    digest,
    rgbhash,
    saved,
    unexpected_ink,
)
from sharedpointer.winio import Capture, Lease, now


def streams(events):
    return [
        (a["role"], a["stage"], a["request"], a["color"], a["paths"])
        for a in events
        if a["op"] == "lines"
    ]


def receipt(base, role, stage, paper, job, when):
    x, y, w, h = ZONES[role]
    area = paper.crop((x, y, x + w, y + h))
    box = base / "transport" / role
    after = box / f"{stage}-after.png"
    area.save(after, compress_level=2)
    info = dict(
        agent_id=role,
        stage=stage,
        request=job["receipt"]["request"],
        strokes=job["receipt"]["strokes"][stage - 1],
        status="visible",
        pixels=rgbhash(area),
        captured=when,
    )
    atomic(box / f"{stage}-receipt.json", info)
    return info


class Record(Journal):
    def __init__(self, pen, work, film=True):
        super().__init__(pen, work, film=film, monitor=True)
        self.confirmed = 0
        self.groups = []

    def draw(self, role, stage, request, c, paths, agent_id):
        super().draw(role, stage, request, c, paths, agent_id)
        self.groups.append((c, paths))

    def feedback(self):
        return anchors(self.groups, self.colors, self.size)

    def sync(self):
        try:
            super().sync()
        except RuntimeError as e:
            if not str(e).startswith("Paint has not shown"):
                raise
            logical = flatten(streams(rows(self.root / "actions.jsonl")))
            if not mend(
                self, self.p.paper(saved(self.root / "unconfirmed.png")), logical, active=True
            ):
                raise
            super().sync()
        self.confirmed = self.p.n
        self.groups.clear()

    def restore(self, lines, previous, confirmed, frames, prior):
        self.previous = previous
        self.confirmed = confirmed
        for a in lines:
            print(json.dumps(a, separators=(",", ":")), file=self.log)
        self.n = len(lines)
        self.first = now() - max(lines[-1]["end"], frames[-1]["t"] if frames else 0) - 0.18
        for frame in frames:
            f = f"film/{self.frame:05}.jpg"
            require(f == frame["file"], "unexpected frame name")
            shutil.copyfile(prior / f, self.root / f)
            print(json.dumps(frame), file=self.images)
            self.frame += 1
        self.p.n = 0
        for r, s, q, c, paths in streams(lines):
            if self.p.n >= confirmed:
                self.pending.extend(paths)
                self.groups.append((c, paths))
                self.strokes += len(paths)
                self.points += sum(len(p) for p in paths)
                self.probe = (c, paths)
            self.p.n += len(paths)

    def checkpoint(self, exc):
        self.previous.save(self.root / "last-confirmed.png", compress_level=2)
        info = dict(
            error=str(exc),
            hwnd=self.p.t["hwnd"],
            pid=self.p.t["pid"],
            sent=self.p.n,
            confirmed=self.confirmed,
            actions=digest(rows(self.root / "actions.jsonl")),
            pixels=rgbhash(self.previous),
            ink=self.p.col,
        )
        write(self.root / "interrupted.json", info)


def reattach(pen, frame, base, work, steps, prior, on_attached=None):
    stopped = read(prior / "interrupted.json")
    require(
        stopped["hwnd"] == pen.t["hwnd"] and stopped["pid"] == pen.t["pid"], "different document"
    )
    lines = rows(prior / "actions.jsonl")
    require(
        lines and lines[0]["op"] == "prepare" and all(a["op"] != "save" for a in lines),
        "not a resumable prefix",
    )
    require(digest(lines) == stopped["actions"], "changed tape")
    previous = saved(prior / "last-confirmed.png")
    require(rgbhash(previous) == stopped["pixels"], "previous capture changed")
    ops = streams(lines)
    require(
        steps[: len(ops)] == ops and sum(len(e[4]) for e in ops) == stopped["sent"],
        "prefix mismatch",
    )
    require(
        stopped["ink"] in COLORS and frame.getpixel(pen.well) == COLORS[stopped["ink"]],
        "paint color changed",
    )
    require(layout.ready(frame, pen.edge), "pencil not selected")
    if stopped["confirmed"] == stopped["sent"]:
        require(
            rgbhash(pen.paper(frame)) == stopped["pixels"],
            "canvas changed since the last checkpoint",
        )
    pen.col = stopped["ink"]
    rec = Record(pen, work)
    try:
        rec.restore(lines, previous, stopped["confirmed"], rows(prior / "frames.jsonl"), prior)
        if (prior / "unexpected.png").exists():
            # Older receipts checked only the final same-colour group. Prove a
            # delayed refresh using both the frozen captures and the real screen.
            current = pen.paper(frame)
            require(
                rgbhash(current) == rgbhash(saved(prior / "unexpected.png")),
                "screen changed after the pause",
            )
            recent = [(c, [p]) for _, _, _, c, paths in ops for p in paths][-400:]
            cutoff = len(recent) - len(rec.pending)
            require(cutoff > 0, "no earlier groups available")
            past = anchors(recent[:cutoff], COLORS, pen.size)
            present = anchors(recent, COLORS, pen.size)
            lag = len(misses(previous, past))
            require(lag > 0 and not misses(current, present), "unverified pending paint")
            paths = [ps[0] for _, ps in recent]
            require(
                unexpected_ink(previous, current, paths) is None,
                "pixels outside the recent original input",
            )
            rec.pending = paths
            rec.groups = recent
            write(
                work / "refresh-check.json",
                dict(
                    unshown_at_last_check=lag,
                    verified_anchors=len(present),
                    missed_after_refresh=0,
                    unexplained_outside=0,
                    pixels=rgbhash(current),
                ),
            )
        for layer in ("round-1.png", "round-2.png"):
            if (prior / layer).is_file():
                shutil.copyfile(prior / layer, work / layer)
        if on_attached:
            on_attached(len(ops), pen.paper(frame))
        # An earlier, already repaired timeout can leave a diagnostic PNG
        # behind. Only use it as the current checkpoint for an actual timeout.
        if (prior / "unconfirmed.png").exists() and stopped["error"].startswith(
            "Paint has not shown"
        ):
            screen = pen.paper(saved(prior / "unconfirmed.png"))
            require(
                rgbhash(screen) == rgbhash(pen.paper(frame)),
                "canvas changed since confirmation timed out",
            )
            mend(rec, screen, flatten(ops), active=True)
        elif rec.pending and stopped["error"] == "user cursor moved":
            current = pen.paper(frame)
            require(
                unexpected_ink(previous, current, rec.pending) is None,
                "unexplained change at user handoff",
            )
            if misses(current, rec.feedback()):
                mend(rec, current, flatten(ops), active=True)
        rec.sync()
        require(rgbhash(rec.previous) == rgbhash(pen.paper(pen.shot())), "unconfirmed paper")
        rec.screenshot(True)
        return rec, len(ops)
    except Exception:
        rec.close()
        raise


def execute(job, resume=None, live=False):
    base = folder(job)
    initial = read(base / "initial.json")
    steps = seal(base)
    people = load(base)
    # Reject an unsafe edge before opening an input lease, even on resume.
    view = initial.get("layout")
    if view and view["ratio"] != 1:
        for _, _, _, _, paths in steps:
            for path in paths:
                for x, y in path:
                    layout.point(view, x, y)
    target = read(base / "document" / "window.json")["target"]
    total = sum(len(e[4]) for e in steps)
    require(not (base / "result.json").exists(), "already completed")
    prior = None
    if resume is not None:
        require(resume.isdigit() and len(resume) <= 3, "invalid resume number")
        prior = base / ("take-" + str(int(resume)))
        work = base / ("take-" + str(int(resume) + 1))
    else:
        work = base / "take-1"
    require(not work.exists(), "run already exists")
    print("READY", len(people), target["hwnd"], total, len(steps), work.name, flush=True)
    with Lease() as lease, ExitStack() as overlays:
        pen, frame = attach(base, lease)
        if prior is None:
            require(
                rgbhash(pen.paper(frame)) == initial["pixels"],
                "original blank canvas changed before dispatch",
            )
        work.mkdir(exist_ok=False)

        def connect(offset, expected):
            ready = {}
            for i, (r, _, _, _, paths) in enumerate(steps):
                if i < offset:
                    ready[r] = paths[-1][-1]
                else:
                    ready.setdefault(r, paths[0][0])
            ready = {r: pen.point(x, y) for r, (x, y) in ready.items()}
            pen.live = overlays.enter_context(
                rendering(pen.t, True, paint=True, ready=ready, root=work)
            )
            clean = pen.paper(pen.shot())
            require(rgbhash(clean) == rgbhash(expected), "overlay affected verification image")
            print("LIVE", len(ready), pen.live.source, flush=True)

        if prior is None:
            rec, start = Record(pen, work), 0
        else:
            rec, start = reattach(pen, frame, base, work, steps, prior, connect if live else None)
        last_print = 0

        def event(kind, **kw):
            row = dict(
                event=kind,
                time=round(now() - rec.first, 6),
                hwnd=pen.t["hwnd"],
                pid=pen.t["pid"],
                **kw,
            )
            with (work / "host.jsonl").open("a", encoding="utf8") as f:
                print(json.dumps(row, separators=(",", ":")), file=f)

        witness = Witness(rec)
        try:
            event(
                "opened" if start == 0 else "continued",
                offset=start,
                requests={r: p["receipt"]["request"] for r, p in people.items()},
            )
            if not start:
                rec.begin()
            if live:
                # Queued agents wait at their first requested point. A resumed
                # agent starts at its last accepted endpoint, never a fake path.
                if prior is None:
                    connect(0, rec.previous)
                event("live", source=pen.live.source, agents=list(people))
            for i in range(start, len(steps)):
                r, s, q, c, paths = steps[i]
                rec.draw(r, s, q, c, paths, r)
                final = i + 1 == len(steps) or steps[i + 1][1] != s
                if final or i == 0 or rec.points >= 2780 or rec.strokes >= 78:
                    rec.sync()
                    if final or now() - last_print > 8:
                        print(
                            "Verified",
                            pen.n,
                            "/",
                            total,
                            "stage",
                            s,
                            r,
                            "time",
                            round(now() - rec.first, 2),
                            flush=True,
                        )
                        last_print = now()
                    event("confirmed", strokes=pen.n, phase=s, batch=i)
                    if live and pen.n >= total * 0.54 and not (work / "live-progress.png").exists():
                        with Capture(pen.t) as cap:
                            cap.grab("display").save(work / "live-progress.png", compress_level=2)
                    if final:
                        mend(rec, rec.previous, flatten(steps[: i + 1]))
                        moment = round(now() - rec.first, 6)
                        rec.previous.save(work / f"round-{s}.png", compress_level=2)
                        rec.screenshot(True)
                        for role, item in people.items():
                            info = receipt(base, role, s, rec.previous, item, moment)
                            event("layer", **info)
            if live:
                # Verify the physical screen independently once the windows
                # have been destroyed, before issuing a real Save click.
                with Capture(pen.t) as cap:
                    cap.grab("display").save(work / "live-window.png", compress_level=2)
                physical = pen.shot().crop(pen.box)
                pen.live = None
                overlays.close()
                time.sleep(0.09)
                require(
                    rgbhash(pen.shot().crop(pen.box)) == rgbhash(physical),
                    "different canvas after overlay removal",
                )
                require(
                    rgbhash(pen.paper(pen.shot())) == rgbhash(rec.previous),
                    "different paper after overlay removal",
                )
            meta = rec.finish("J16.png")
            require(meta["strokes"] == total, "unaccounted strokes")
            event("saved", strokes=total, pixels=meta["pixels"])
            result = dict(
                job=job,
                folder=work.name,
                hwnd=pen.t["hwnd"],
                pid=pen.t["pid"],
                time=meta["seconds"],
                strokes=total,
                actors=len(people),
                pixels=meta["pixels"],
            )
            save_once(base / "result.json", result)
            print(result, flush=True)
        except Exception as exc:
            rec.checkpoint(exc)
            event("stopped", error=str(exc), sent=pen.n, confirmed=rec.confirmed)
            raise
        finally:
            witness.close()
            rec.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("--resume")
    parser.add_argument(
        "--live",
        action="store_true",
        help="show named, click-through pointers during actual MCP input",
    )
    a = parser.parse_args()
    execute(a.job, a.resume, a.live)
