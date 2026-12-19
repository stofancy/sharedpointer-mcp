"""Check per-contributor MCP receipts, then interleave complete pencil paths without changing per-agent order."""

import heapq
import json

from PIL import Image

from sharedpointer.channel import read
from sharedpointer.guards import require
from sharedpointer.paint.atlas.gateway import digest, jobdir, local_view, pixels, save_once
from sharedpointer.paint.atlas.spec import BOX, ZONES, H, W, validate
from sharedpointer.paint.batching import batches


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]


def verify_transport(msg, tool, args, client, endpoint):
    expected = digest(args)
    proofs = 0
    for entries in (client, endpoint):
        matches = [e for e in entries if e["receipt"]["request"] == msg["request"]]
        if not matches:
            continue
        require(len(matches) == 1, "duplicate MCP evidence")
        entry = matches[0]
        require(
            entry["tool"] == tool
            and entry["receipt"] == msg
            and entry["agent_id"] == msg["agent_id"]
            and entry["endpoint_pid"] == msg["endpoint_pid"]
            and entry["began_ns"] <= msg["time_ns"] <= entry["finished_ns"],
            "inconsistent MCP transport proof",
        )
        if "launcher_pid" in entry:
            require(
                entry["launcher_pid"] in (msg["endpoint_pid"], msg.get("endpoint_parent_pid")),
                "unrelated launcher",
            )
        require(entry["arguments_hash"] == expected, "client request hash differs")
        proofs += 1
    require(proofs > 0, "missing MCP transport proof")


def load(base, partial=False):
    initial = read(base / "initial.json")
    require(
        tuple(initial["box"]) == tuple(initial.get("layout", {}).get("box", BOX))
        and initial["roles"] == list(ZONES),
        "plate changed",
    )
    people = {}
    seen = set()
    for r in ZONES:
        box = base / "transport" / r
        if partial and not (box / "draw.json").is_file():
            continue
        obs = read(box / "observe.json")
        proposal = read(box / "draw.json")
        rec = proposal["receipt"]
        layers = proposal["layers"]
        require(len(layers) == 2, "two layers required")
        require([validate(r, layer) for layer in layers] == rec["vertices"], "changed coordinates")
        require([len(layer) for layer in layers] == rec["strokes"], "wrong count")
        require(
            rec["status"] == "queued"
            and obs["status"] == "observed"
            and rec["digest"] == digest(layers),
            "wrong queue receipt",
        )
        require(
            rec["observation"] == obs["request"]
            and rec["token"] == obs["token"]
            and obs["initial"] == initial["pixels"],
            "stale observation",
        )
        require(
            tuple(obs["rectangle"]) == ZONES[r] and tuple(obs["canvas"]) == (W, H),
            "wrong client rectangle",
        )
        with Image.open(box / "before.png") as before:
            require(
                pixels(local_view(base, r)) == obs["screenshot"] == pixels(before), "wrong MCP view"
            )
        log = rows(box / "client.jsonl") if (box / "client.jsonl").exists() else []
        received = rows(box / "endpoint.jsonl") if (box / "endpoint.jsonl").exists() else []
        for msg, name in [(obs, "observe"), (rec, "draw")]:
            require(
                msg["hwnd"] == initial["hwnd"] and msg["pid"] == initial["pid"], "different window"
            )
            require(
                msg["role"] == r == msg["agent_id"] and msg["request"] not in seen, "invalid actor"
            )
            seen.add(msg["request"])
            # Check both sides when available. An external MCP client writes no client log.
            args = (
                {}
                if name == "observe"
                else dict(token=msg["token"], strokes=layers[0], details=layers[1])
            )
            verify_transport(msg, name, args, log, received)
        people[r] = proposal
    return people


SCHEDULE_VERSION = 2


def recorded_plan(people, initial):
    # Old notebooks do not carry a version. Existing seals must reproduce their original order.
    version = initial.get("schedule_version", 1)
    require(type(version) is int and version in (1, SCHEDULE_VERSION), "unknown schedule version")
    return plan(people, brief_first_turn=version == 2)


def plan(people, *, turn_limit=5, group=batches, brief_first_turn=True):
    """Preserve both layer order and per-role path order. Parameters enable offline comparisons."""
    if type(turn_limit) is not int or turn_limit < 1:
        raise ValueError("turn_limit must be a positive integer")
    ops = []
    for stage in [1, 2]:
        todo = []
        for i, (r, item) in enumerate(people.items()):
            groups = list(group(item["layers"][stage - 1]))
            effort = [sum(map(len, paths)) + len(paths) * 7 + 38 for _, paths in groups]
            total = sum(effort)
            heapq.heappush(todo, (0, i, 0, 0, total, r, groups, effort))
        while todo:
            _, i, idx, spent, total, r, groups, effort = heapq.heappop(todo)
            # Progress of participants is normalized by their own work. One
            # quantum never contains parts of different strokes.
            limit = min(1360, max(185, total / 12))
            used = 0
            # Let every ready contributor begin before anyone gets a second batch.
            first_turn = brief_first_turn and idx == 0
            for _ in range(1 if first_turn else turn_limit):
                c, paths = groups[idx]
                ops.append((r, stage, people[r]["receipt"]["request"], c, paths))
                used += effort[idx]
                idx += 1
                if idx >= len(groups) or used >= limit:
                    break
            spent += used
            if idx < len(groups):
                heapq.heappush(todo, (spent / total, i, idx, spent, total, r, groups, effort))
    return ops


def summary(people, steps):
    def changes(index):
        return sum(a[index] != b[index] for a, b in zip(steps, steps[1:]))

    info = {
        r: dict(
            request=v["receipt"]["request"],
            digest=v["receipt"]["digest"],
            strokes=v["receipt"]["strokes"],
            vertices=v["receipt"]["vertices"],
        )
        for r, v in people.items()
    }
    return dict(
        actors=info,
        count=len(info),
        strokes=sum(len(e[4]) for e in steps),
        vertices=sum(len(p) for e in steps for p in e[4]),
        batches=len(steps),
        changes=changes(0),
        colors=changes(3),
        schedule=digest(steps),
    )


def seal(base):
    people = load(base)
    steps = recorded_plan(people, read(base / "initial.json"))
    info = summary(people, steps)
    if (base / "sealed.json").exists():
        require(read(base / "sealed.json") == info, "submitted work changed")
    else:
        save_once(base / "sealed.json", info)
    return steps


if __name__ == "__main__":
    import sys

    base = jobdir(sys.argv[1])
    people = load(base, partial=True)
    steps = recorded_plan(people, read(base / "initial.json"))
    meta = summary(people, steps)
    for name, v in meta.pop("actors").items():
        print(name, v["strokes"], v["vertices"])
    print(meta)
