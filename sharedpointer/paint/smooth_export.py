"""Prepare verified Paint pixels and the same cursor shapes as the live overlay."""

import json
import shutil
import subprocess

from PIL import Image

from sharedpointer.channel import read
from sharedpointer.cursors import STYLES, sprite, style
from sharedpointer.media import local, need, run
from sharedpointer.paint.media_export import HERE, captures


def controls(wh, dpi, cal):
    x, y = cal.get("well", [1510, 132])
    sw = round(dpi * 41 / 192)
    sh = round(60 * dpi / 192)
    return [(x - sw, y - sw, sw * 2, sw * 2), (0, wh[1] - sh, round(272 * dpi / 192), sh)]


def compact_controls(base, parts, wh, dest):
    """Pack only real color-well and status-bar pixels for the portable example."""
    info = read(local(base, "document/window.json"))
    rects = controls(wh, info["target"]["dpi"], info.get("layout", {}))
    frames, _ = captures(base, parts, read(base / "result.json"), wh)
    stride = sum(h for _, _, _, h in rects)
    width = max(w for _, _, w, _ in rects)
    need(width * stride * len(frames) <= 33554432, "too many UI samples")
    sheet = Image.new("RGB", (width, stride * len(frames)))
    y0 = 0
    for file in frames:
        with Image.open(file) as im:
            need(im.size == wh, "sample layout mismatch")
            for x, y, w, h in rects:
                sheet.paste(im.crop((x, y, x + w, y + h)), (0, y0))
                y0 += h
    sheet.save(dest, format="PNG")


def smooth(ff, base, parts, box, actors, wh, output, size, duration, fps, tmp, atlas):
    node = shutil.which("node")
    need(node, "Smooth export requires Node.js on PATH (no npm packages are needed).")
    work = parts[-1]
    doc = base / "document"
    info = (
        read(local(base, doc / "window.json")) if atlas and (doc / "window.json").is_file() else {}
    )
    cal = info.get("layout", {})
    screen_dpi = info.get("target", {}).get("dpi", 192)
    with Image.open(work / "J16.png") as source:
        paper = source.convert("RGBA")
    # Normalize only the recording's window geometry, keeping one position
    # on the timeline per original document pixel at all Windows DPI levels.
    k = paper.width / (box[2] - box[0])
    vw, vh = round(wh[0] * k), round(wh[1] * k)
    left, top = round(box[0] * k), round(box[1] * k)
    rect = [left, top, left + paper.width, top + paper.height]
    dpi = round(screen_dpi * k)
    cfg = dict(
        width=vw,
        height=vh,
        box=rect,
        job=base.name,
        output=str(output),
        size=size,
        seconds=duration,
        fps=fps,
        ffmpeg=ff,
        atlas=atlas,
        styles={},
        sprites={},
        samples=[],
        rects=[],
    )
    with Image.open(work / "paint.png") as im:
        client = im.convert("RGBA")
        if k != 1:
            client = client.resize((vw, vh), Image.Resampling.LANCZOS)
            client.paste(paper, (left, top))
        (tmp / "window.raw").write_bytes(client.tobytes())
    (tmp / "paper.raw").write_bytes(paper.tobytes())
    shutil.copyfile(work / "actions.jsonl", tmp / "actions.jsonl")
    colors = set()
    for actor in sorted(
        actors, key=lambda k: list(STYLES).index(k) if k in STYLES else len(STYLES)
    ):
        label, tint = style(actor, colors, paint=True)
        cfg["styles"][actor] = [label, tint, actor]
        colors.add(tint)
        options = []
        left = actor in ("profile", "rear", "nozzle", "elevations")
        above = actor in ("radome", "canopy", "inlet", "wheels", "fin", "nozzle", "details")
        for i, (on_left, t) in enumerate(
            [(left, above), (not left, above), (left, not above), (not left, not above)]
        ):
            w, h, hx, hy, raw = sprite(label, tint, dpi, on_left, t, limit=vw)
            name = f"cursor-{len(colors)}-{i}.raw"
            (tmp / name).write_bytes(raw)  # premultiplied BGRA in the actual Win32 layer
            options.append([name, w, h, hx, hy])
        cfg["sprites"][actor] = options
    # Sample only two small areas of the original UI. The pointer layer is
    # confined to the paper. Never draw our own progress or synthetic controls.
    actual = (work / "actual" / "frames.jsonl").is_file()
    packed = local(base, work / "controls.png")
    if atlas and (actual or packed.is_file()):
        rects = controls(wh, screen_dpi, cal)
        sheet = None
        if actual:
            frames, _ = captures(base, parts, read(base / "result.json"), wh)
            count = len(frames)
        else:
            stride = sum(h for _, _, _, h in rects)
            with Image.open(packed) as im:
                count, extra = divmod(im.height, stride)
                need(
                    im.width == max(w for _, _, w, _ in rects)
                    and not extra
                    and count >= 2
                    and im.width * im.height <= 33554432,
                    "invalid packed UI samples",
                )
                sheet = im.convert("RGB")
        cfg["rects"] = [
            [
                round(x * k),
                round(y * k),
                round((x + w) * k) - round(x * k),
                round((y + h) * k) - round(y * k),
            ]
            for x, y, w, h in rects
        ]
        with (tmp / "chrome.raw").open("wb") as f:
            n = min(count, max(2, int(duration * 4)))
            for i in range(n):
                idx = round((count - 1) * i / (n - 1))
                if sheet is None:
                    with Image.open(frames[idx]) as im:
                        need(im.size == wh, "recording dimensions changed")
                        strips = [im.crop((x, y, x + w, y + h)) for x, y, w, h in rects]
                else:
                    strips = []
                    offset = idx * stride
                    for _, _, w, h in rects:
                        strips.append(sheet.crop((0, offset, w, offset + h)))
                        offset += h
                for strip, (_, _, dw, dh) in zip(strips, cfg["rects"]):
                    strip = strip.convert("RGBA")
                    if k != 1:
                        strip = strip.resize((dw, dh), Image.Resampling.LANCZOS)
                    f.write(strip.tobytes())
                cfg["samples"].append(idx)
    cfg["hw"] = False
    try:
        run(
            [
                ff,
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"color=c=white:s={size[0]}x{size[1]}:r={fps}",
                "-frames:v",
                "1",
                "-c:v",
                "h264_nvenc",
                "-pix_fmt",
                "yuv420p",
                "-f",
                "null",
                "-",
            ],
            timeout=12,
        )
        cfg["hw"] = True
    except (RuntimeError, subprocess.TimeoutExpired):
        pass
    for trial in [cfg["hw"], False]:
        cfg["hw"] = trial
        (tmp / "config.json").write_text(json.dumps(cfg), encoding="utf8")
        try:
            answer = run([node, str(HERE / "viewer" / "smooth.js"), str(tmp)], timeout=1800)
            return json.loads(answer)
        except RuntimeError:
            if not trial:
                raise
