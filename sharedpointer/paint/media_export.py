"""Offline MP4 export for one completed Paint job. No desktop APIs or arbitrary output paths."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from sharedpointer.channel import ROLE, atomic, read

HERE = Path(__file__).resolve().parent


def tool(bound=True):
    fields = dict(
        mode=dict(
            type="string",
            enum=["live", "smooth"],
            default="smooth",
            description="live: time-lapse of actual foreground samples. smooth: retimed strokes with one colored named cursor per agent.",
        ),
        duration_seconds=dict(type="integer", minimum=10, maximum=180, default=46),
        fps=dict(
            type="integer",
            enum=[24, 25, 30, 60],
            description="Default 60 for smooth or 30 for live.",
        ),
    )
    if not bound:
        fields["job"] = dict(type="string", pattern="^[A-Za-z][A-Za-z0-9_-]{0,31}$")
    return dict(
        name="export_video",
        description="Render an existing completed Paint job to local H.264 MP4, skipping idle time. Does not replay inputs or touch the desktop. Returns the verified video file path, dimensions, frame rate and duration.",
        inputSchema=dict(
            type="object",
            properties=fields,
            required=[] if bound else ["job"],
            additionalProperties=False,
        ),
    )


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def local(root, name):
    p = (root / name).resolve()
    need(p.is_relative_to(root.resolve()), "file is outside the recording")
    return p


def ffmpeg():
    configured = os.environ.get("FFMPEG")
    if configured:
        if not Path(configured).is_file():
            raise ValueError("FFMPEG must point to an existing executable.")
        return str(Path(configured).resolve())
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError) as exc:
        raise ValueError("Install the video extra or set FFMPEG to the FFmpeg executable.") from exc


def takes(base, atlas):
    if atlas:
        r = read(local(base, "result.json"))
        name = r["folder"]
        need(
            re.fullmatch(r"take-[1-9][0-9]{0,2}", name) and r["job"] == base.name,
            "invalid completed job",
        )
        return [local(base, "take-" + str(i)) for i in range(1, int(name[5:]) + 1)], r
    return [base], None


def read_lines(path):
    return [json.loads(s) for s in path.read_text(encoding="utf8").splitlines() if s.strip()]


def source(base, atlas):
    parts, r = takes(base, atlas)
    work = parts[-1]
    meta = read(local(base, work / "manifest.json"))
    need(
        meta["app"] == "mspaint.exe" and meta["version"] == 1 and meta["document"] == "J16.png",
        "invalid Paint manifest",
    )
    for filename, hashkey in [("J16.png", "png"), ("actions.jsonl", "actions")]:
        p = local(base, work / filename)
        need(
            p.stat().st_size < 32000000
            and hashlib.sha256(p.read_bytes()).hexdigest() == meta[hashkey],
            "recording mismatch: " + filename,
        )
    rows = read_lines(work / "actions.jsonl")
    need(
        len(rows) == meta["count"] and rows[0]["op"] == "prepare" and rows[-1]["op"] == "save",
        "partial Paint journal",
    )
    box = rows[0]["box"]
    need(
        len(box) == 4
        and all(type(i) is int for i in box)
        and [meta["width"], meta["height"]]
        == rows[0]["canvas"]
        == ([3072, 1536] if atlas else [2560, 1440]),
        "incorrect paper dimensions",
    )
    scale = [box[2] - box[0], box[3] - box[1]] != rows[0]["canvas"]
    if scale:
        need(
            rows[0].get("view", {}).get("box") == box
            and (box[2] - box[0], box[3] - box[1]) == (4298, 2149),
            "unsupported view transform",
        )
    actors = list(dict.fromkeys(e.get("agent_id", e["role"]) for e in rows if e["op"] == "lines"))
    need(0 < len(actors) <= 64 and all(ROLE.fullmatch(k) for k in actors), "bad pointer IDs")
    need(
        sum(len(e["paths"]) for e in rows if e["op"] == "lines") == meta["strokes"],
        "missing strokes",
    )
    with Image.open(local(base, work / "paint.png")) as window:
        w, h = window.size
        need(
            0 <= box[0] < box[2] <= w and 0 <= box[1] < box[3] <= h and w * h <= 33554432,
            "paper outside client",
        )
        with Image.open(work / "J16.png") as saved:
            need(list(saved.size) == rows[0]["canvas"], "PNG dimensions changed")
            paper = saved.convert("RGB")
        need(hashlib.sha256(paper.tobytes()).hexdigest() == meta["pixels"], "PNG pixels changed")
        if scale:
            from sharedpointer.paint.layout import proof

            proof(window.convert("RGB"), box, paper)
        else:
            need(
                window.crop(box).convert("RGB").tobytes() == paper.tobytes(),
                "paper and saved PNG differ",
            )
    return parts, r, meta, box, actors, (w, h)


def captures(base, parts, r, wh):
    frames = []
    for part in parts:
        folder = local(base, part / "actual")
        path = local(base, folder / "frames.jsonl")
        if not path.exists():
            continue
        rows = read_lines(path)
        for i, item in enumerate(rows):
            need(
                item["file"] == f"{i:05}.jpg"
                and (not r or (item["hwnd"], item["pid"]) == (r["hwnd"], r["pid"])),
                "sample does not belong to this session",
            )
            f = local(base, folder / item["file"])
            need(f.is_file(), "missing video sample")
            frames.append((f, item["sent_at_capture"]))
    need(
        len(frames) >= 2, "No live window samples. Choose smooth mode for a journal-only recording."
    )
    with Image.open(frames[0][0]) as im:
        need(im.size == wh, "sample layout mismatch")
    # Preserve the first and last frames during each wait, including the final save.
    short = [
        f
        for i, (f, n) in enumerate(frames)
        if i == 0 or i == len(frames) - 1 or n != frames[i - 1][1] or n != frames[i + 1][1]
    ]
    return short, len(frames)


def run(cmd, *, timeout=480, **kw):
    p = subprocess.run(
        cmd,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=timeout,
        capture_output=True,
        **kw,
    )
    if p.returncode:
        raise RuntimeError(
            (p.stderr or p.stdout)[-1450:].decode("utf8", "replace") or "encoder failed"
        )
    return p.stdout.decode("utf8", "replace")


def encode_live(ff, files, wh, output, size, frames, fps, tmp):
    w, h = size
    hold = round(1.6 * fps)
    rate = f"{len(files) * fps}/{frames - hold}"
    vf = f"fps={fps},crop=trunc(iw/2)*2:trunc(ih/2)*2,scale={w}:{h}:flags=lanczos:out_range=tv,setsar=1,tpad=stop_mode=clone:stop_duration=3"
    args = [
        ff,
        "-hide_banner",
        "-loglevel",
        "error",
        "-xerror",
        "-threads",
        "4",
        "-f",
        "image2pipe",
        "-framerate",
        rate,
        "-c:v",
        "mjpeg",
        "-i",
        "pipe:0",
        "-filter_threads",
        "6",
        "-vf",
        vf,
        "-frames:v",
        str(frames),
        "-pix_fmt",
        "yuv420p",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "14",
        "-threads",
        "8",
        "-g",
        str(fps * 2),
        "-movflags",
        "+faststart",
        str(output),
    ]
    with (tmp / "encode.log").open("wb") as err:
        proc = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            try:
                with proc.stdin:
                    for f in files:
                        proc.stdin.write(f.read_bytes())
            except (BrokenPipeError, OSError):
                if proc.poll() is None:
                    proc.wait(timeout=5)
            if proc.wait(timeout=120):
                raise RuntimeError((tmp / "encode.log").read_text(errors="replace")[-1250:])
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def verify(ff, output, frames):
    status = run(
        [
            ff,
            "-hide_banner",
            "-nostats",
            "-loglevel",
            "error",
            "-xerror",
            "-progress",
            "pipe:1",
            "-threads",
            "6",
            "-i",
            str(output),
            "-map",
            "0:v:0",
            "-f",
            "null",
            "-",
        ]
    )
    got = re.findall(r"^frame=(\d+)", status, flags=re.M)
    need(
        got and int(got[-1]) == frames and "progress=end" in status, "decoded frame count mismatch"
    )


def export(base, args, atlas=True):
    need(
        isinstance(args, dict) and not (set(args) - {"mode", "duration_seconds", "fps"}),
        "invalid video arguments",
    )
    mode = args.get("mode", "smooth")
    duration = args.get("duration_seconds", 46)
    fps = args.get("fps", 60 if mode == "smooth" else 30)
    need(
        mode in ("live", "smooth")
        and type(duration) is int
        and 10 <= duration <= 180
        and type(fps) is int
        and fps in (24, 25, 30, 60),
        "unsupported mode, duration or frame rate",
    )
    base = Path(base).absolute()
    need(
        ROLE.fullmatch(base.name) and base.resolve().parent == base.parent.resolve(),
        "invalid job folder",
    )
    need(
        (base / ("result.json" if atlas else "manifest.json")).is_file(),
        "Complete and save this Paint job before exporting.",
    )
    ff = ffmpeg()
    parts, r, meta, box, actors, wh = source(base, atlas)
    frames = duration * fps
    factor = min(1, 3840 / wh[0], 2160 / wh[1])
    size = [int(v * factor) // 2 * 2 for v in wh]
    dest = local(base, "exports")
    dest.mkdir(exist_ok=True)
    name = base.name + "-" + mode + f"-{fps}fps-" + secrets.token_hex(3) + ".mp4"
    result = dict(
        status="exported",
        job=base.name,
        mode=mode,
        path=str(dest / name),
        duration_seconds=duration,
        resolution=size,
        fps=fps,
        frames=frames,
        actors=len(actors),
        strokes=meta["strokes"],
        codec="H.264",
        audio=False,
    )
    with tempfile.TemporaryDirectory(dir=dest, prefix="render-") as td:
        tmp = Path(td)
        output = tmp / "render.mp4"
        if mode == "live":
            files, total = captures(base, parts, r, wh)
            result.update(
                source="actual Paint client captures, condensed", samples=total, used=len(files)
            )
            encode_live(ff, files, wh, output, size, frames, fps, tmp)
        else:
            from sharedpointer.paint.smooth_export import smooth

            result.update(
                smooth(ff, base, parts, box, actors, wh, output, size, duration, fps, tmp, atlas)
            )
        verify(ff, output, frames)
        result.update(bytes=output.stat().st_size, verified=True)
        output.rename(dest / name)
    atomic((dest / name).with_suffix(".json"), result)
    return result
