"""The Paint example owns caption placement, installed drawing fonts and capture hints."""

import os
from functools import lru_cache
from pathlib import Path

from PIL import ImageChops, ImageFont

from sharedpointer.cursors import style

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


@lru_cache(maxsize=32)
def installed_font(name, size):
    # The demonstration turns text rendered by locally installed fonts into pen strokes.
    path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name
    if not path.is_file():
        raise RuntimeError(
            f"Full drawing requires the Windows font {name}. Use --short to test without it."
        )
    return ImageFont.truetype(str(path), size)


def sides(key):
    return (
        key in ("profile", "rear", "nozzle", "elevations"),
        key in ("radome", "canopy", "inlet", "wheels", "fin", "nozzle", "details"),
    )


def appearance(key, colors):
    return (*style(key, colors, STYLES), sides(key))


def live_pointers(target, **options):
    from sharedpointer.live import Live
    from sharedpointer.winio import Capture

    # Use a window DC only if it agrees with the visible Paint window.
    source = "exclude"
    with Capture(target) as cap:
        frame = cap.grab("display")
        for candidate in ("client", "paint"):
            try:
                other = cap.grab(candidate)
            except RuntimeError:
                continue
            if ImageChops.difference(frame, other).getbbox() is None:
                source = candidate
                break
    return Live(target, appearance=appearance, source=source, **options)
