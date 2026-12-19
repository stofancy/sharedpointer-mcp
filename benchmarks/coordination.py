"""Deterministic counterfactuals on one synthetic window. Never sends desktop input."""

import base64
import io
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

from sharedpointer import channel
from sharedpointer.broker import Broker, Frame, RegionPolicy, Reject

REGIONS = {"A": [0, 0, 0.31, 1], "B": [0.34, 0, 0.65, 1], "C": [0.69, 0, 1, 1]}
X = {"A": 110, "B": 400, "C": 690}
CASES = ("core", "wait_for_slowest", "wait_for_receipt", "whole_window", "no_patch_check")


def run(case="core", *, coupled=True):
    """A moves B's target exactly once in the coupled fixture. C thinks for 500 ms."""
    if case not in CASES:
        raise ValueError(case)

    class Policy(RegionPolicy):
        def plan(self, old, cur, *args):
            if case == "whole_window" and ImageChops.difference(old.im, cur.im).getbbox():
                raise Reject("window changed")
            return super().plan(cur if case == "no_patch_check" else old, cur, *args)

    target = dict.fromkeys(REGIONS, 80)
    correct = dict.fromkeys(REGIONS, 0)
    sent = dict.fromkeys(REGIONS, 0)
    done = {}
    wrong = rejected = peak = 0
    now = 0.0
    calls = {}
    views = {}

    def screen():
        im = Image.new("RGB", (800, 300), "white")
        for role, x in X.items():
            y = target[role]
            im.paste("black", (x - 15, y - 15, x + 15, y + 15))
        return im

    def perform(start, end, role, key):
        nonlocal wrong
        distance = 48 if sent[role] == 1 else 0
        if start == (X[role], target[role]) and end == (start[0] + distance, start[1]):
            correct[role] += 1
            target[role] = 300 - target[role]
            if coupled and role == "A" and correct[role] == 1:
                target["B"] = 300 - target["B"]
        else:
            wrong += 1
        return now, now

    def submit(role, method, **args):
        key = f"{ms:022x}{ord(role):02x}"
        box = root / role
        channel.atomic(
            box / (key + ".ask"), dict(method=method, args=args, stamp=now, deadline=now + 1)
        )
        calls[role] = box / (key + ".reply")

    with tempfile.TemporaryDirectory(dir=Path.cwd()) as td:
        root = Path(td) / "session"
        broker = Broker(
            root,
            REGIONS,
            Policy(REGIONS, screen().size),
            perform,
            lambda e: None,
            clock=lambda: now,
        )
        ms = 0
        for role in REGIONS:
            submit(role, "observe")
        for ms in range(0, 5001, 10):
            now = ms / 1000
            frame = Frame(now, screen())
            if case == "wait_for_receipt":
                broker.complete(frame)
                if broker.pending:
                    continue
            broker.tick(frame)
            peak = max(peak, len(broker.pending))
            for role, path in list(calls.items()):
                if not path.exists():
                    continue
                view = views[role] = channel.read(calls.pop(role))
                if view["status"] == "sent":
                    sent[role] += 1
                    if sent[role] == 3:
                        done[role] = ms
                elif view["status"] == "rejected":
                    rejected += 1
                elif view["status"] != "observed":
                    raise RuntimeError(view["status"])
            if len(done) == len(REGIONS):
                break
            for role, view in views.items():
                if role in calls or role in done:
                    continue
                if ms < 500 and (role == "C" or case == "wait_for_slowest"):
                    continue
                # Each client selects the dark control using only its returned JPEG.
                x = X[role]
                with Image.open(io.BytesIO(base64.b64decode(view["jpeg"]))) as im:
                    y = min((80, 220), key=lambda y: im.getpixel((x, y))[0])
                at = [x / 799, y / 299]
                if sent[role] == 1:
                    submit(role, "drag", token=view["token"], start=at, end=[(x + 48) / 799, at[1]])
                else:
                    submit(role, "click", token=view["token"], at=at)
        broker.close()
    return dict(
        tasks=sum(n == 3 for n in correct.values()),
        sent=sum(sent.values()),
        wrong=wrong,
        rejected=rejected,
        pending_peak=peak,
        fast_pair_ms=max(done["A"], done["B"]),
        last_ms=max(done.values()),
    )


if __name__ == "__main__":
    for coupled in (False, True):
        print("coupled" if coupled else "independent")
        for case in CASES:
            print(case, json.dumps(run(case, coupled=coupled)))
