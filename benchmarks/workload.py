"""Create real MCP receipts on a synthetic sheet in an isolated data directory."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from sharedpointer.paint.atlas import scheduler
from sharedpointer.paint.atlas.gateway import pixels
from sharedpointer.paint.atlas.spec import BOX, ZONES, H, W


def submissions(full=False):
    """Run twelve actual transport clients, with no HWND, PID or input host."""
    with tempfile.TemporaryDirectory(dir=Path.cwd(), prefix="test-") as tmp:
        job = "Benchmark"
        base = Path(tmp).resolve() / "paint" / "atlas" / "jobs" / job
        base.mkdir(parents=True)
        sheet = Image.new("RGB", (W, H), "white")
        sheet.save(base / "round-0.png")
        metadata = dict(
            schedule_version=scheduler.SCHEDULE_VERSION,
            job=job,
            pid=0,
            hwnd=0,
            roles=list(ZONES),
            box=BOX,
            pixels=pixels(sheet),
        )
        (base / "initial.json").write_text(json.dumps(metadata), encoding="utf8")
        env = dict(os.environ, SHAREDPOINTER_HOME=str(Path(tmp).resolve()), PYTHONUTF8="1")

        def send(role):
            args = [
                sys.executable,
                "-m",
                "sharedpointer.paint.atlas.submit",
                role,
                "both",
                "--job",
                job,
            ]
            if not full:
                args.append("--short")
            result = subprocess.run(
                args, env=env, capture_output=True, text=True, encoding="utf8", timeout=90
            )
            if result.returncode:
                raise RuntimeError(f"{role} submission failed: {result.stderr[-800:]}")

        with ThreadPoolExecutor(max_workers=len(ZONES)) as pool:
            list(pool.map(send, ZONES))
        people = scheduler.load(base)
        if len({item["receipt"]["connection"] for item in people.values()}) != len(ZONES):
            raise RuntimeError("Expected a separate MCP connection for every role")
        return people


def workload_id(people):
    # Exclude timestamps, process IDs, random request and session identifiers.
    paths = {role: user["layers"] for role, user in people.items()}
    return hashlib.sha256(
        json.dumps(paths, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


if __name__ == "__main__":
    jobs = submissions("--full" in sys.argv)
    stats = scheduler.summary(jobs, scheduler.plan(jobs))
    print(workload_id(jobs), stats["strokes"], stats["vertices"], stats["batches"])
