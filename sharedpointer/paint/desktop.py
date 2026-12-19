"""Control a new owned Microsoft Paint document only. No in-app automation API."""

import ctypes as C
import json
import secrets
import struct
import subprocess
import sys
import time
import zlib
from ctypes import wintypes as W
from pathlib import Path

from sharedpointer import foreground as ft
from sharedpointer.guards import require
from sharedpointer.paths import PAINT as HERE
from sharedpointer.winio import (
    Capture,
    CInt,
    H,
    Lease,
    Ptr,
    U,
    ancestor,
    close,
    fn,
    foreground,
    guard,
    kernel,
    now,
    u,
    unlocked_mouse,
    window_at,
)

WIDTH, HEIGHT = 2560, 1440
SETTINGS = HERE / "session.json"


def idle_start():
    idle = (U * 2)(8, 0)
    require(u.GetLastInputInfo(idle), "desktop state unavailable")
    stamp = idle[1]
    if (C.windll.kernel32.GetTickCount() - stamp) % 2**32 <= 4500:
        print("Waiting for 4.5 seconds of idle time. Move the mouse to cancel.", flush=True)
        while (C.windll.kernel32.GetTickCount() - stamp) % 2**32 <= 4500:
            time.sleep(0.05)
            require(
                u.GetLastInputInfo(idle) and idle[1] == stamp, "desktop in use, startup cancelled"
            )
    require(unlocked_mouse() and not u.GetAsyncKeyState(27) & 0x8000, "startup cancelled")


def write(f, d):
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")


def read(f):
    return json.loads(f.read_text(encoding="utf8"))


def blank(f, size=(WIDTH, HEIGHT)):
    # Empty white document only. No clipboard, artwork, templates or overlays.
    def chunk(name, b):
        return struct.pack("!I", len(b)) + name + b + struct.pack("!I", zlib.crc32(name + b))

    assert not f.exists()
    with f.open("xb") as handle:
        w, h = size
        handle.write(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack("!2I5B", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\xff" * w * 3) * h, 1))
            + chunk(b"IEND", b"")
        )


def confirm_paint(pid):
    process = fn(kernel, "OpenProcess", H, U, CInt, U)(4096, 0, pid)
    require(process, "cannot verify foreground process")
    try:
        data = C.create_unicode_buffer(2048)
        n = U(len(data))
        require(
            fn(kernel, "QueryFullProcessImageNameW", CInt, H, U, W.LPWSTR, Ptr)(
                process, 0, data, C.byref(n)
            ),
            "cannot verify executable",
        )
        require(Path(data.value).name.casefold() == "mspaint.exe", "foreground is not Paint")
    finally:
        close(process)


def active(name):
    a = ft.current()
    require(name in a["title"], "new Paint document not in foreground")
    confirm_paint(a["pid"])
    return a


def find_doc(f):
    found = []

    def inspect(h, _):
        buf = C.create_unicode_buffer(512)
        if u.IsWindowVisible(h) and u.GetWindowTextW(h, buf, 512) and f.stem in buf.value:
            pid = U()
            u.GetWindowThreadProcessId(h, C.byref(pid))
            found.append((h, pid.value))
        return 1

    u.EnumWindows(C.WINFUNCTYPE(CInt, H, C.c_ssize_t)(inspect), 0)
    if len(found) != 1:
        return None
    h, pid = found[0]
    confirm_paint(pid)
    return h


def activate_doc(f, h):
    idle_start()
    require(find_doc(f) == h, "unknown document")
    fn(u, "ShowWindow", CInt, H, CInt)(h, 3)
    fn(u, "SetForegroundWindow", CInt, H)(h)
    time.sleep(0.35)
    if foreground() == h:
        return
    pos = fn(u, "SetWindowPos", CInt, H, H, CInt, CInt, CInt, CInt, U)
    require(pos(h, -1, 0, 0, 0, 0, 3), "cannot show document")
    try:
        time.sleep(0.35)
        pt = W.POINT(0, 0)
        require(u.ClientToScreen(h, C.byref(pt)), "cannot verify Paint title bar")
        pt.x += 900
        pt.y -= 20
        require(
            pt.y > 1
            and ancestor(window_at(pt), 2) == h
            and unlocked_mouse()
            and not u.GetAsyncKeyState(27) & 0x8000,
            "activation area not safe",
        )
        require(u.InitializeTouchInjection(1, 3), "cannot start activation")
        for flags in (0x10006, 0x20006, 0x40000):
            ft.emit(dict(x=0, y=0), [(0, (pt.x, pt.y), flags)])
            time.sleep(0.04)
    finally:
        pos(h, -2, 0, 0, 0, 0, 3)
    time.sleep(0.32)


def newdoc(label, recover=False, *, folder_override=None, size=(WIDTH, HEIGHT)):
    idle_start()
    if recover:
        require(folder_override is None, "cannot reuse a custom session")
        (f,) = list((HERE / "sessions").glob("*-" + label + "/J16-" + label + "-*.png"))
        folder = f.parent
        require(not (folder / "window.json").exists(), "already initialized")
    else:
        folder = folder_override or HERE / "sessions" / (time.strftime("%Y%m%d-%H%M%S-") + label)
        folder.mkdir(exist_ok=False, parents=True)
        f = folder / ("J16-" + label + "-" + secrets.token_hex(3) + ".png")
        blank(f, size)
        subprocess.Popen(
            ["mspaint.exe", str(f)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    deadline = now() + 14
    while now() < deadline:
        time.sleep(0.3)
        try:
            a = active(f.stem)
            break
        except (RuntimeError, ValueError):
            h = find_doc(f)
            if h:
                activate_doc(f, h)
    else:
        raise RuntimeError("new document did not become active")
    guard(a)
    fn(u, "ShowWindow", CInt, H, CInt)(a["hwnd"], 3)
    time.sleep(1.1)
    a = active(f.stem)
    state = dict(target=a, file=str(f), folder=str(folder), label=label)
    if folder_override is None:
        write(SETTINGS, state)
    write(folder / "window.json", state)
    print(a, folder.name, flush=True)
    with Capture(a) as cap:
        shot = cap.grab()
        shot.save(folder / "start.png")
        if folder_override is None:
            shot.save(HERE / "screen.png")
    return state


def current():
    d = read(SETTINGS)
    t = d["target"]
    a = active(Path(d["file"]).stem)
    require(a["pid"] == t["pid"] and a["hwnd"] == t["hwnd"], "different Paint instance")
    require(
        all(a[k] == t[k] for k in ("x", "y", "width", "height", "dpi")), "window moved or resized"
    )
    return d, a


def grab():
    d, t = current()
    with Capture(t) as cap:
        cap.grab().save(HERE / "screen.png")
    print(t)


if __name__ == "__main__":
    with Lease():
        if sys.argv[1] == "new":
            newdoc(sys.argv[2])
        elif sys.argv[1] == "grab":
            grab()
