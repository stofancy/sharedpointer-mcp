"""Local, per-session, one-writer mailboxes. Trusted same Windows user only."""

import base64
import io
import json
import os
import re
import secrets
import time
from contextlib import suppress
from pathlib import Path

from sharedpointer.paths import DATA

IDENT = re.compile(r"[0-9a-f]{24}")
ROLE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,31}")

LINK = DATA / "runtime" / "regions.json"


def atomic(path, data):
    tmp = path.with_name(path.name + "." + secrets.token_hex(6) + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    os.replace(tmp, path)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def validate_roles(roles):
    if len({k.casefold() for k in roles}) != len(roles) or any(
        not ROLE.fullmatch(k)
        or k.lower() == "closed"
        or re.fullmatch(r"(?i:con|prn|aux|nul|com\d|lpt\d)", k)
        for k in roles
    ):
        raise ValueError("use distinct Windows-safe client names")


def create(root, roles):
    validate_roles(roles)
    root.mkdir(exist_ok=False)
    for role in roles:
        box = root / role
        box.mkdir()
        atomic(box / "profile.json", dict(role=role))


def publish(root, roles, link=None):
    """Publish one local pointer to this session. No stored registration or network listener."""
    link = link or LINK
    link.parent.mkdir(exist_ok=True, parents=True)
    atomic(link, {role: str((root / role).resolve()) for role in roles})


def region(role, link=None):
    link = link or LINK
    active = read(link) if link.is_file() else {}
    if role not in active:
        raise ValueError("no active foreground session for this region")
    box = Path(active[role])
    if not (box / "profile.json").exists() or read(box / "profile.json") != dict(role=role):
        raise ValueError("region binding expired")
    return box


def exchange(box, method, args, timeout=12, *, agent_id=None):
    """Transport only. A missing acknowledgment never causes implicit replay."""
    rid = secrets.token_hex(12)
    ready = box / (rid + ".reply")
    stop = box.parent / "closed"
    if stop.exists():
        raise ValueError("session closed")
    stamp = time.perf_counter()
    item = dict(method=method, args=args, stamp=stamp, deadline=stamp + timeout)
    if agent_id is not None:
        if not isinstance(agent_id, str) or not ROLE.fullmatch(agent_id):
            raise ValueError("invalid agent ID")
        item["agent_id"] = agent_id
    atomic(box / (rid + ".ask"), item)
    with suppress(OSError, ValueError):
        while time.perf_counter() - stamp < timeout:
            if ready.exists():
                return read(ready)
            if stop.exists() or not box.exists():
                break
            time.sleep(0.008)
        atomic(box / (rid + ".cancel"), {})
        if ready.exists():
            return read(ready)
    return dict(
        status="unavailable" if method == "observe" else "unknown",
        request=rid,
        reason="no receipt, observe before any further action",
    )


def requests(box, limit=8192):
    for p in sorted(box.glob("*.ask"), key=lambda k: k.stat().st_mtime_ns):
        if not IDENT.fullmatch(p.stem):
            continue
        claimed = p.with_suffix(".read")
        if claimed.exists():
            continue
        p.rename(claimed)
        if claimed.stat().st_size > limit:
            yield p.stem, {}
            continue
        try:
            req = read(claimed)
        except (OSError, ValueError):
            req = {}
        yield p.stem, req


def jpeg(im):
    im = im.copy()
    im.thumbnail((960, 688))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, subsampling=0)
    return base64.b64encode(buf.getvalue()).decode("ascii")
