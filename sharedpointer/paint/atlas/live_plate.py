"""Create a fresh Paint sheet. Twelve clients submit the contributors' designs over MCP.
This command never reads a recording or invokes a model."""

import argparse
import json
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import ImageChops

from sharedpointer.channel import read
from sharedpointer.cursors import sprite
from sharedpointer.guards import require
from sharedpointer.paint import layout
from sharedpointer.paint.atlas.execute import execute
from sharedpointer.paint.atlas.gateway import jobdir as folder
from sharedpointer.paint.atlas.plate_audit import check
from sharedpointer.paint.atlas.scheduler import rows
from sharedpointer.paint.atlas.session import open_document
from sharedpointer.paint.atlas.spec import BOX, ZONES
from sharedpointer.paint.desktop import write
from sharedpointer.paint.journal import saved


def changed(delta, threshold=1):
    a, b, c = delta.split()
    return sum(ImageChops.lighter(ImageChops.lighter(a, b), c).histogram()[threshold:])


def display_check(work, metadata, box):
    if metadata["source"] == "exclude":
        return dict(included_in_desktop_capture=False)
    delta = ImageChops.difference(saved(work / "live-window.png"), saved(work / "paint.png"))
    visual = {}
    for agent, item in metadata["agents"].items():
        rect = item.get("bounds")
        if not rect:
            # Legacy live reports precede storage of bounds; those documents
            # use the original 192-DPI fixed layout and never touch the edge.
            x, y = item["last"]
            w, h, hx, hy, _ = sprite(
                item["title"],
                item["color"],
                192,
                agent in ("profile", "rear", "nozzle"),
                agent in ("radome", "canopy", "inlet", "wheels", "fin", "nozzle"),
            )
            rect = (x - hx, y - hy, x - hx + w, y - hy + h)
        visual[agent] = (tuple(rect), changed(delta.crop(rect), 18))
    for rect, _ in visual.values():
        delta.paste("black", rect)
    return dict(
        included_in_desktop_capture=True,
        changes_at_pointers={k: v[1] for k, v in visual.items()},
        changed_paper_pixels_elsewhere=changed(delta.crop(box)),
    )


def verify(base, reference=None):
    report = check(base)
    init = read(base / "initial.json")
    mapping = init.get("layout") or dict(origin=BOX[:2], ratio=1)
    work = base / read(base / "result.json")["folder"]
    takes = [base / f"take-{n}" for n in range(1, int(work.name.split("-")[1]) + 1)]
    sessions = [read(path / "cursors.json") for path in takes]
    metadata = sessions[-1].copy()
    live = []

    def identities(data):
        return {k: (v["title"], v["color"]) for k, v in data["agents"].items()}

    for path, part in zip(takes, sessions):
        require(
            part["closed"]
            and part["peak"] == len(ZONES)
            and identities(part) == identities(metadata),
            "live agent mapping changed",
        )
        require(
            (part["pid"], part["hwnd"]) == (report["pid"], report["hwnd"]),
            "wrong target during live input",
        )
        current = rows(path / "cursors.jsonl")
        require(
            len(current) == part["submissions"]
            and all(e["visible"] == len(ZONES) for e in current),
            "missing cursor trace",
        )
        live.extend(current)
    for key in ("submissions", "frames", "updates"):
        metadata[key] = sum(p[key] for p in sessions)
    metadata["takes"] = len(sessions)
    metadata["max_dispatch_ms"] = max(e["dispatch_ms"] for e in live)
    metadata["p95_dispatch_ms"] = sorted(e["dispatch_ms"] for e in live)[
        (len(live) * 95 - 1) // 100
    ]
    actions = [r for r in rows(work / "actions.jsonl") if r["op"] in ("lines", "retouch")]
    require(
        metadata["peak"] == len(ZONES) and metadata["closed"] and not metadata["error"],
        "pointer layer incomplete",
    )
    require(
        (metadata["hwnd"], metadata["pid"]) == (report["hwnd"], report["pid"]),
        "wrong window for live pointers",
    )
    require(
        len(set(a["color"] for a in metadata["agents"].values())) == len(ZONES),
        "pointer colors repeated",
    )
    require(
        len(set(a["title"] for a in metadata["agents"].values())) == len(ZONES),
        "pointer captions repeated",
    )
    require(len(live) == len(actions) == metadata["submissions"], "unmatched pointer update")
    for event, action in zip(live, actions):
        paths = action["paths"] if action["op"] == "lines" else [action["points"]]
        x, y = paths[-1][-1]
        require(
            (event["kind"], event["agent_id"], event["request"], event["count"], event["endpoint"])
            == (
                action["op"],
                action["role"],
                action["request"],
                len(paths),
                list(layout.point(mapping, x, y)),
            ),
            "incorrect cursor event",
        )
    report.update(live=metadata, display=display_check(work, metadata, init["box"]))
    if reference:
        report["comparison"] = dict(
            reference=reference.name,
            different_pixels=changed(
                ImageChops.difference(saved(work / "J16.png"), saved(reference))
            ),
        )
    write(base / "live-audit.json", report)
    return report


def send_one(job, r, short=False):
    result = subprocess.run(
        [sys.executable, "-m", "sharedpointer.paint.atlas.submit", r, "both", "--job", job]
        + (["--short"] if short else []),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        stdin=subprocess.DEVNULL,
        encoding="utf8",
        capture_output=True,
        timeout=60,
    )
    require(result.returncode == 0, r + " MCP failed: " + result.stderr[-800:])
    return r


def launch(job, short=False):
    folder_path = folder(job)
    require(not folder_path.exists(), "choose a new job name")
    print("New Paint document:", job, flush=True)
    from sharedpointer.winio import C, U, u, unlocked_mouse

    print("等待桌面空闲 5 秒。可以按住 Esc 取消。", flush=True)
    deadline = time.monotonic() + 60
    while True:
        info = (U * 2)(8, 0)
        require(
            u.GetLastInputInfo(info) and not u.GetAsyncKeyState(27) & 0x8000, "startup cancelled"
        )
        if ((C.windll.kernel32.GetTickCount() - info[1]) % 2**32) > 4900 and unlocked_mouse():
            break
        require(time.monotonic() < deadline, "桌面仍在使用，已取消。")
        time.sleep(0.1)
    open_document(job)
    with ThreadPoolExecutor(max_workers=len(ZONES)) as pool:
        results = list(pool.map(lambda r: send_one(job, r, short), ZONES))
    print("MCP submissions:", results, flush=True)
    execute(job, live=True)
    report = verify(folder_path)
    print(
        "VERIFIED",
        report["actors"],
        "operators",
        report["strokes"],
        "strokes",
        report["seconds"],
        "seconds",
        flush=True,
    )
    print(folder_path / "live-audit.json", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--job")
    p.add_argument("--short", action="store_true", help="12-client input and save smoke test")
    p.add_argument("--verify", help="verify an existing live job without touching the desktop")
    p.add_argument(
        "--reference", type=Path, help="optional earlier PNG for a separate pixel comparison"
    )
    a = p.parse_args()
    if a.verify:
        print(json.dumps(verify(folder(a.verify), a.reference), ensure_ascii=False, indent=2))
    else:
        launch(
            a.job
            or time.strftime(("Check" if a.short else "Live") + "%y%m%d-%H%M%S-")
            + secrets.token_hex(2),
            a.short,
        )


if __name__ == "__main__":
    main()
