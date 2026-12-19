"""Compare isolated scheduling and cursor changes on identical MCP proposals."""

import argparse
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from benchmarks.workload import submissions, workload_id
from sharedpointer.cursors import STYLES
from sharedpointer.paint.atlas import scheduler
from sharedpointer.paint.atlas.spec import COLORS, H, W


def individual(strokes):
    for ink, path in strokes:
        yield ink, [path]


def measure(people, steps):
    # Validate the exact logical input first. Elapsed time would depend on the
    # machine, paint refresh and window scale. Report only dispatch counts.
    sequence = defaultdict(list)
    stage = 1
    for role, phase, request, ink, paths in steps:
        if phase < stage or request != people[role]["receipt"]["request"]:
            raise ValueError("Incorrect ordering or identity")
        stage = phase
        sequence[(role, phase)].extend([[ink, path] for path in paths])
    for role, item in people.items():
        for phase, layer in enumerate(item["layers"], 1):
            if sequence[(role, phase)] != layer:
                raise ValueError(f"Work changed for {role}")
    stats = scheduler.summary(people, steps)
    first = []
    lag = []
    for phase in (1, 2):
        total = {role: len(user["layers"][phase - 1]) for role, user in people.items()}
        done = Counter()
        count = 0
        worst = 0
        for role, s, _, _, paths in steps:
            if phase != s:
                continue
            if not done[role]:
                worst = max(worst, count)
            for _ in paths:
                done[role] += 1
                count += 1
                fractions = [done[r] / n for r, n in total.items()]
                lag.append(max(fractions) - min(fractions))
        first.append(worst)
    return dict(
        batches=stats["batches"],
        role_switches=stats["changes"],
        color_switches=stats["colors"],
        last_first_stroke_after=first,
        mean_progress_spread_pct=round(100 * sum(lag) / len(lag), 2),
    )


def schedules(people):
    planned = scheduler.plan(people)
    order = list(people)
    return {
        "default": planned,
        "serial": sorted(planned, key=lambda row: (row[1], order.index(row[0]))),
        "single_group_turn": scheduler.plan(people, turn_limit=1),
        "brief_first_turn": scheduler.plan(people, brief_first_turn=True),
        "unbatched": scheduler.plan(people, group=individual),
    }


def rotations(people):
    """Rotate tie-break order so every role goes first and last once."""
    results = defaultdict(list)
    items = list(people.items())
    for index in range(len(items)):
        reordered = dict(items[index:] + items[:index])
        for mode, steps in schedules(reordered).items():
            metrics = measure(reordered, steps)
            results[mode].append(metrics)

    def interval(values):
        return [min(values), max(values)]

    return {
        mode: {
            "stage1": interval([row["last_first_stroke_after"][0] for row in rows]),
            "stage2": interval([row["last_first_stroke_after"][1] for row in rows]),
            "switches": interval([row["role_switches"] for row in rows]),
            "colors": interval([row["color_switches"] for row in rows]),
            "spread": interval([row["mean_progress_spread_pct"] for row in rows]),
        }
        for mode, rows in results.items()
    }


def motion(steps):
    rows = [dict(seq=0, op="prepare", palette=COLORS, canvas=[W, H])]
    for role, phase, _, ink, paths in steps:
        rows.append(
            dict(seq=len(rows), op="lines", agent_id=role, stage=phase, color=ink, paths=paths)
        )
    rows.append(dict(seq=len(rows), op="save"))
    payload = dict(
        styles=STYLES, lines="\n".join(json.dumps(row, separators=(",", ":")) for row in rows)
    )
    result = subprocess.run(
        ["node", str(Path(__file__).with_name("motion.js"))],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf8",
        timeout=90,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-1200:])
    return json.loads(result.stdout)


def evaluate(full):
    people = submissions(full)
    variants = schedules(people)
    stats = scheduler.summary(people, variants["default"])
    return dict(
        workload="full" if full else "short",
        sha256=workload_id(people),
        clients=len(people),
        strokes=stats["strokes"],
        vertices=stats["vertices"],
        schedule={key: measure(people, steps) for key, steps in variants.items()},
        rotations=rotations(people),
        motion=motion(variants["default"]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full", action="store_true", help="Use all Windows font-based drawing plans"
    )
    print(json.dumps(evaluate(parser.parse_args().full), indent=2))
