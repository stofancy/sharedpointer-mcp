"""Render named pointer sprites in memory, without any desktop access."""

import os
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Same names and colors as the twelve-person recording. Unknown agents get
# their stable MCP name and the next free color, never a process or request ID.
STYLES = {
    "planform": ("整机俯视", "#6840dd"),
    "profile": ("左侧视图", "#006bee"),
    "front": ("正前视图", "#068377"),
    "rear": ("正后视图", "#c63477"),
    "radome": ("机鼻", "#b15112"),
    "canopy": ("双座舱盖", "#1358ba"),
    "inlet": ("进气口", "#ad33bd"),
    "wheels": ("前起落架", "#117246"),
    "fin": ("垂尾", "#c43043"),
    "nozzle": ("尾喷口", "#00788c"),
    "mast": ("刊头", "#42506d"),
    "legends": ("图注", "#d34c02"),
    "plan": ("整机俯视", "#7150e9"),
    "elevations": ("侧视 · 正视", "#0974e6"),
    "details": ("局部特写", "#e73c61"),
    "editor": ("主控 · 图注", "#00896c"),
}
COLORS = tuple(c for n, c in list(STYLES.values())[:12])


def style(agent, used=(), paint=True):
    label, wanted = STYLES.get(agent, (agent, None)) if paint else (agent, None)
    if not wanted or wanted in used:
        wanted = next((c for c in COLORS if c not in used), None)
    if not wanted:
        import colorsys

        for n in range(360):
            rgb = colorsys.hsv_to_rgb((n * 0.618033989) % 1, 0.88, 0.68)
            wanted = "#%02x%02x%02x" % tuple(round(x * 255) for x in rgb)
            if wanted not in used:
                break
    return label, wanted


@lru_cache(maxsize=32)
def installed_font(name, size):
    # The demonstration turns text rendered by locally installed fonts into pen strokes.
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name
    if not path.is_file():
        raise RuntimeError(
            f"Full drawing requires the Windows font {name}. Use --short to test without it."
        )
    return ImageFont.truetype(str(path), size)


@lru_cache(maxsize=16)
def font(size):
    root = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in ("msyhbd.ttc", "msyh.ttc", "simhei.ttf", "segoeuib.ttf", "arialbd.ttf"):
        if (root / name).is_file():
            return ImageFont.truetype(str(root / name), size)
    return ImageFont.load_default(size)


def sprite(label, color, dpi, left=False, above=False, limit=480):
    """One arrow and caption in premultiplied BGRA, with an exact hotspot."""
    scale = max(0.5, min(2, dpi / 192))
    k = 3

    def unit(v):
        return round(v * scale)

    f = font(max(10, unit(24)) * k)
    max_span = max(34, min(unit(350), limit - unit(106)))
    if f.getlength(label) / k > max_span:
        while len(label) > 1 and f.getlength(label + "…") / k > max_span:
            label = label[:-1]
        label += "…"
    width = round(f.getlength(label) / k) + unit(34)
    height = unit(44)
    dx = -width - unit(14) if left else unit(29)
    dy = -height - unit(14) if above else unit(33)
    x = unit(12) - min(dx, 0)
    y = unit(12) - min(dy, 0)
    w = x + max(unit(50), dx + width) + unit(12)
    h = y + max(unit(48), dy + height) + unit(12)
    image = Image.new("RGBA", (w * k, h * k))
    d = ImageDraw.Draw(image)
    arrow = [
        ((x + unit(a)) * k, (y + unit(b)) * k) for a, b in ((0, 0), (11, 41), (21, 26), (38, 21))
    ]
    d.line(arrow + [arrow[0]], "white", max(3, unit(7) * k), joint="curve")
    for ax, ay in arrow:
        r = unit(3) * k
        d.ellipse((ax - r, ay - r, ax + r, ay + r), "white")
    d.polygon(arrow, color)
    label_left = (x + dx) * k
    t = (y + dy) * k
    d.rounded_rectangle(
        (label_left, t, label_left + width * k, t + height * k), unit(11) * k, fill=color
    )
    box = f.getbbox(label)
    d.text(
        (label_left + (width * k - box[0] - box[2]) // 2, t + (height * k - box[1] - box[3]) // 2),
        label,
        font=f,
        fill="white",
    )
    image = image.resize((w, h), Image.Resampling.LANCZOS)
    shade = Image.new("RGBA", (w, h), (12, 22, 38, 0))
    shade.putalpha(
        image.getchannel("A")
        .filter(ImageFilter.GaussianBlur(max(1, unit(4))))
        .point(lambda a: round(a * 0.33))
    )
    result = Image.new("RGBA", (w, h))
    result.alpha_composite(shade, (0, unit(3)))
    result.alpha_composite(image)
    return w, h, x, y, result.tobytes("raw", "BGRa")
