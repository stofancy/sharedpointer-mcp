"""Single foreground window touch controller. Windows x64, Python 3.12."""

import ctypes as c
import ctypes.wintypes as w
import os
import time

u = c.WinDLL("user32", use_last_error=True)
u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
u.SetThreadDpiAwarenessContext(c.c_void_p(-4))

U = c.c_uint32


class Info(c.Structure):
    _fields_ = [
        ("type", U),
        ("id", U),
        ("frame", U),
        ("flags", U),
        ("device", w.HANDLE),
        ("hwnd", w.HWND),
        ("xy", w.POINT),
        ("others", w.POINT * 3),
        ("time", U),
        ("history", U),
        ("data", c.c_int),
        ("keys", U),
        ("perf", c.c_uint64),
        ("button", U),
    ]


class Touch(c.Structure):
    _fields_ = [
        ("p", Info),
        ("flags", U),
        ("mask", U),
        ("area", w.RECT),
        ("raw", w.RECT),
        ("angle", U),
        ("pressure", U),
    ]


assert c.sizeof(Touch) == 144


def require(ok, why):
    if not ok:
        raise ValueError(why)


def current():
    h = u.GetForegroundWindow()
    require(h and u.IsWindowVisible(h) and not u.IsIconic(h), "no visible foreground target")
    pid = U()
    u.GetWindowThreadProcessId(h, c.byref(pid))
    if os.getenv("FT_EXPECT_PID"):
        require(pid.value == int(os.environ["FT_EXPECT_PID"]), "outside allowed process")
    if os.getenv("FT_EXPECT_HWND"):
        require(h == int(os.environ["FT_EXPECT_HWND"]), "outside allowed window")
    title = c.create_unicode_buffer(512)
    u.GetWindowTextW(h, title, 512)
    r = w.RECT()
    p = w.POINT()
    require(
        u.GetClientRect(h, c.byref(r)) and u.ClientToScreen(h, c.byref(p)), "client unavailable"
    )
    return dict(
        pid=pid.value,
        hwnd=h,
        title=title.value,
        x=p.x,
        y=p.y,
        width=r.right,
        height=r.bottom,
        dpi=u.GetDpiForWindow(h),
    )


def guard(t):
    require(not (u.GetAsyncKeyState(27) & 0x8000), "escape")
    require(current() == t, "foreground, title, bounds or DPI changed")
    require(
        not any(u.GetAsyncKeyState(k) & 0x8000 for k in [2, 4, 16, 17, 18, 91, 92]),
        "modifier or mouse button active",
    )


def same(t, x, y):
    # WinUI Paint places parts of its client surface in PopupWindowSiteBridge
    # windows. Root-owner lookup still binds those surfaces to the authorized
    # Paint window, while the immediate root lookup rejects valid pixels.
    return u.GetAncestor(u.WindowFromPoint(w.POINT(t["x"] + x, t["y"] + y)), 3) == t["hwnd"]


def emit(t, entries):
    arr = (Touch * len(entries))()
    for v, (idx, xy, flags) in zip(arr, entries):
        x, y = t["x"] + xy[0], t["y"] + xy[1]
        v.p.type = 2
        v.p.id = idx
        v.p.flags = flags
        v.p.xy = w.POINT(x, y)
        v.mask = 7
        v.area = w.RECT(x - 2, y - 2, x + 2, y + 2)
        v.angle = 90
        v.pressure = 512
    for _ in range(8):
        if u.InjectTouchInput(len(arr), arr):
            return
        err = c.get_last_error()
        if err != 21:
            break
        time.sleep(0.002)
    raise c.WinError(err)
