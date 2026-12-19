"""One Paint host. Tool calls are multiprocess and strokes are dispatched by round robin."""

import base64
import io
import json
import secrets
import time
from collections import Counter, deque
from contextlib import ExitStack

from sharedpointer.guards import require
from sharedpointer.paint.batching import batches
from sharedpointer.paint.captions import live_pointers
from sharedpointer.paint.desktop import idle_start, newdoc
from sharedpointer.paint.geometry import ZONES, validate
from sharedpointer.paint.ink import Pen
from sharedpointer.paint.journal import Journal, digest, rgbhash
from sharedpointer.paint.port import channel, room
from sharedpointer.winio import Lease, now


def encode(view):
    buf = io.BytesIO()
    view.save(buf, format="JPEG", quality=95, subsampling=0)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def serve(name, recover=False, continuation=None, live=False):
    root = room(name)
    if recover:
        require(
            not (root / "online").exists() and not (root / "actions.jsonl").exists(),
            "cannot restart an initialized job",
        )
    else:
        root.mkdir(parents=True, exist_ok=False)
    boxes = root / "transport"
    roles = tuple(ZONES)
    if not recover:
        channel.create(boxes, roles)
    with (
        Lease() as lease,
        (root / "broker.jsonl").open("a" if recover else "x", encoding="utf8", buffering=1) as log,
        ExitStack() as overlays,
    ):
        if continuation:
            from sharedpointer.paint.checkpoint import attach

            idle_start()
            pen, rec, resumed = attach(room(continuation), root, lease)
        else:
            d = newdoc(name, recover)
            pen = Pen(d, lease)
            rec = Journal(pen, root)
            resumed = {}
        latest = {}
        current = {}
        ready = deque()
        done = Counter()

        def event(kind, **kw):
            row = dict(t=round(now() - rec.first, 6), event=kind, **kw)
            print(json.dumps(row, ensure_ascii=False), file=log)
            if kind in ("accepted", "drawn", "aborted", "rejected", "opened", "saved"):
                print(
                    kind,
                    kw.get("role", ""),
                    kw.get("stage", ""),
                    kw.get("reason", ""),
                    kw.get("strokes", ""),
                    flush=True,
                )

        def reply(role, rid, status, **extras):
            data = dict(request=rid, status=status, role=role, **extras)
            channel.atomic(boxes / role / (rid + ".reply"), data)

        def view(role):
            im = pen.shot()
            x, y, w, h = ZONES[role]
            left_edge, t, _, _ = pen.box
            return im.crop((left_edge + x, t + y, left_edge + x + w, t + y + h))

        def accept(role, rid, raw):
            if role in current:
                raise ValueError("role busy")
            if done[role] >= 2:
                raise ValueError("role finished")
            agent = raw.get("agent_id", role)
            if not isinstance(agent, str) or not channel.ROLE.fullmatch(agent):
                raise ValueError("invalid agent ID")
            args = raw["args"]
            if now() > raw["deadline"] or (boxes / role / (rid + ".cancel")).exists():
                raise ValueError("cancelled request")
            stage = done[role] + 1
            if raw["method"] == "observe" and not args:
                v = view(role)
                token = secrets.token_hex(12)
                latest[role] = (token, now(), rgbhash(v), agent)
                v.save(boxes / role / f"{stage}-before.png", compress_level=1)
                event("observed", role=role, agent_id=agent, request=rid, stage=stage, token=token)
                reply(
                    role,
                    rid,
                    "observed",
                    agent_id=agent,
                    token=token,
                    next_stage=stage,
                    rectangle=ZONES[role],
                    completed_prefix=resumed.get(role, {}).get("offset", 0) if stage == 1 else 0,
                    jpeg=encode(v),
                )
                return
            if raw["method"] != "draw" or role not in latest:
                raise ValueError("observe first")
            token, ts, before, owner = latest[role]
            if owner != agent:
                raise ValueError("observation belongs to another agent")
            del latest[role]
            if args["token"] != token or args["stage"] != stage or now() - ts > 120:
                raise ValueError("stale observation")
            strokes = args["strokes"]
            count = validate(role, strokes)
            offset = 0
            if resumed and stage == 1:
                prior = resumed[role]
                if digest(strokes) != prior["digest"]:
                    raise ValueError("cannot resume a changed request")
                offset = prior["offset"]
            current[role] = dict(
                request=rid,
                stage=stage,
                agent_id=agent,
                groups=deque(batches(strokes[offset:])),
                strokes=len(strokes),
                deadline=raw["deadline"],
                before=before,
            )
            ready.append(role)
            event(
                "accepted",
                role=role,
                agent_id=agent,
                request=rid,
                stage=stage,
                token=token,
                strokes=len(strokes),
                points=count,
                offset=offset,
                submitted=round(raw["stamp"] - rec.first, 6),
                digest=digest(strokes),
            )

        def execute():
            role = ready.popleft()
            job = current[role]
            rid, stage = job["request"], job["stage"]
            if now() > job["deadline"] or (boxes / role / (rid + ".cancel")).exists():
                raise RuntimeError("interrupted, do not replay partially executed command")
            # Each turn owns at most 7 complete batches. No crossing into another client's stroke.
            for _ in range(min(7, len(job["groups"]))):
                c, paths = job["groups"].popleft()
                rec.draw(role, stage, rid, c, paths, agent_id=job["agent_id"])
                if rec.full():
                    break
            rec.sync()
            if job["groups"]:
                ready.append(role)
                return
            time.sleep(0.12)
            v = view(role)
            after = rgbhash(v)
            if after == job["before"]:
                raise RuntimeError("no visible effect in assigned region")
            v.save(boxes / role / f"{stage}-after.png", compress_level=1)
            done[role] += 1
            event(
                "drawn",
                request=rid,
                role=role,
                agent_id=job["agent_id"],
                stage=stage,
                strokes=job["strokes"],
                pixels=after,
            )
            reply(
                role,
                rid,
                "drawn",
                agent_id=job["agent_id"],
                stage=stage,
                strokes=job["strokes"],
                pixels=after,
                jpeg=encode(v),
            )
            del current[role]

        try:
            if not resumed:
                rec.begin()
            if live:
                pen.live = overlays.enter_context(live_pointers(pen.t, root=root))
            event("opened", hwnd=pen.t["hwnd"], pid=pen.t["pid"], canvas=pen.box)
            channel.atomic(root / "online", dict(roles=roles))
            deadline = now() + 420
            while sum(done.values()) < len(roles) * 2:
                if now() > deadline:
                    raise RuntimeError("drawing time limit")
                pen.check()
                arrivals = []
                for role in roles:
                    for rid, raw in channel.requests(boxes / role, 6_000_000):
                        arrivals.append((raw.get("stamp", 0), role, rid, raw))
                for stamp, role, rid, raw in sorted(arrivals):
                    try:
                        accept(role, rid, raw)
                    except (KeyError, ValueError, TypeError) as err:
                        reply(role, rid, "rejected", reason=str(err))
                        event("rejected", role=role, reason=str(err), request=rid)
                if ready:
                    execute()
                else:
                    time.sleep(0.045)
            if live:
                pen.live = None
                overlays.close()
                time.sleep(0.09)
            m = rec.finish("J16.png")
            event("saved", strokes=m["strokes"], pixels=m["pixels"])
            print(m, flush=True)
        except Exception as e:
            event("aborted", reason=str(e))
            raise
        finally:
            channel.atomic(boxes / "closed", {})
            rec.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument(
        "--live", action="store_true", help="show a colored cursor for each acting MCP agent"
    )
    flag = parser.add_mutually_exclusive_group()
    flag.add_argument("--recover-open", action="store_true")
    flag.add_argument("--continue-from")
    args = parser.parse_args()
    serve(args.name, args.recover_open, args.continue_from, args.live)
