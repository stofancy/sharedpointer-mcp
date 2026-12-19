"""Condense recorded window states and animate named pointers in dispatch order."""

import hashlib
import io
import math
import secrets
import tempfile
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from sharedpointer import media, region_tape
from sharedpointer.cursors import sprite, style
from sharedpointer.media import need


def tracks(commands, frames):
    """The active cursor reaches each target. Others can travel between their own turns."""
    paths = {}
    starts = []
    for i, action in enumerate(commands):
        first = i * frames // len(commands)
        last = (i + 1) * frames // len(commands) - 1
        starts.append(first)
        points = paths.setdefault(action["role"], {})
        points[first] = action["start"]
        points[last] = action["end"]
    return starts, {key: (sorted(path), path) for key, path in paths.items()}


def position(track, frame):
    ticks, points = track
    i = bisect_right(ticks, frame)
    if not i or i == len(ticks):
        return points[ticks[0 if not i else -1]]
    a, b = ticks[i - 1 : i + 1]
    t = (frame - a) / (b - a)
    t = t * t * (3 - 2 * t)
    return [x + (y - x) * t for x, y in zip(points[a], points[b])]


def read_sample(path, index, row, original, size):
    root = region_tape.samples(path)
    item = root / f"{index:06d}.jpg"
    need(
        root.resolve().parent == path.parent and item.resolve().parent == root.resolve(),
        "sample outside recording",
    )
    data = item.read_bytes()
    need(hashlib.sha256(data).hexdigest() == row.get("sample_sha256"), "window sample changed")
    with Image.open(io.BytesIO(data), formats=["JPEG"]) as im:
        need(im.size == original, "window geometry changed")
        return im.convert("RGB").resize(size, Image.Resampling.LANCZOS)


def render(path, tape, size, frames, hold):
    header, commands, footer = tape
    target = header["target"]
    original = (target["width"], target["height"])
    w, h = size
    sx, sy = w / original[0], h / original[1]
    starts, paths = tracks(commands, frames - hold)
    colors = {}
    for role in paths:
        colors[role] = style(role, colors.values(), paint=False)[1]

    @lru_cache(maxsize=48)
    def pointer(role, left, above):
        width, height, dx, dy, raw = sprite(
            role, colors[role], max(120, round(target["dpi"] * sx)), left, above, limit=w
        )
        return Image.frombytes("RGBA", (width, height), raw, "raw", "BGRa"), dx, dy

    for index, row in enumerate([*commands, footer]):
        base = read_sample(path, index, row, original, size)
        if row is footer:
            # Leave a clean, unobstructed view of the final observed state.
            yield from [base.tobytes()] * hold
            break
        start = starts[index]
        stop = starts[index + 1] if index + 1 < len(starts) else frames - hold
        active = row["role"]
        for frame in range(start, stop):
            image = base.copy()
            for role in sorted(paths, key=lambda r: r == active):
                x, y = position(paths[role], frame)
                x, y = round(x * sx), round(y * sy)
                icon, dx, dy = pointer(role, False, False)
                if x - dx + icon.width > w or y - dy + icon.height > h:
                    icon, dx, dy = pointer(role, x - dx + icon.width > w, y - dy + icon.height > h)
                if role == active:
                    ImageDraw.Draw(image).ellipse(
                        (x - 9, y - 9, x + 9, y + 9), outline=colors[role], width=2
                    )
                image.paste(icon, (x - dx, y - dy), icon)
            yield image.tobytes()


def export(path, *, fps=60, duration_seconds=None):
    path = Path(path).resolve()
    tape = region_tape.load(path, allow_incomplete=True)
    header, commands, end = tape
    need(header.get("video") is True, "No window samples. Record with --record FILE --video.")
    need("sample_sha256" in end, "no window sample after the last gesture")
    need(type(fps) is int and fps in (30, 60), "choose 30 or 60 fps")
    if duration_seconds is None:
        duration_seconds = min(180, max(3, math.ceil(len(commands) * 0.55 + 0.5)))
    need(type(duration_seconds) is int and 2 <= duration_seconds <= 180, "choose 2 to 180 seconds")
    frames, hold = fps * duration_seconds, fps // 2
    need(frames - hold >= 2 * len(commands), "increase duration or fps to include all gestures")
    w, h = (header["target"][key] for key in ("width", "height"))
    scale = min(1, 1920 / w, 1080 / h)
    size = tuple(int(v * scale) // 2 * 2 for v in (w, h))
    ff = media.ffmpeg()
    suffix = "-" if end["complete"] else "-incomplete-"
    dest = path.with_name(path.stem + suffix + secrets.token_hex(4) + ".mp4")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        out = Path(tmp) / "demo.mp4"
        args = [
            ff,
            "-hide_banner",
            "-loglevel",
            "error",
            "-xerror",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{size[0]}x{size[1]}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out),
        ]
        media.encode(args, render(path, tape, size, frames, hold), Path(tmp))
        media.verify(ff, out, frames)
        out.rename(dest)
    return dict(
        status="exported",
        path=str(dest),
        resolution=size,
        fps=fps,
        frames=frames,
        duration_seconds=duration_seconds,
        verified=True,
        recording_complete=end["complete"],
        missing_receipts=end["missing_receipts"],
        actors=len({c["role"] for c in commands}),
        gestures=len(commands),
        source="recorded window samples with retimed role cursors",
    )
