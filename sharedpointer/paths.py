"""Keep session data out of the checkout and installed package."""

import os
from pathlib import Path


def data_root():
    override = os.environ.get("SHAREDPOINTER_HOME")
    if override:
        root = Path(override).expanduser()
        if not root.is_absolute():
            raise ValueError("SHAREDPOINTER_HOME must be an absolute path")
        return root
    local = os.environ.get("LOCALAPPDATA")
    return Path(local or Path.home() / ".local" / "share") / "SharedPointer"


DATA = data_root()
PAINT = DATA / "paint"
ATLAS = PAINT / "atlas"
