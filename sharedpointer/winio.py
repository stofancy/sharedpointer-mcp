"""Visible desktop only. A gesture owns the physical input stream until button-up."""

from __future__ import annotations

import ctypes as C
import time
from ctypes import wintypes as W
from dataclasses import dataclass

from PIL import Image

from sharedpointer import foreground as ft
from sharedpointer.guards import require

u = ft.u
gdi = C.WinDLL("gdi32", use_last_error=True)
kernel = C.WinDLL("kernel32", use_last_error=True)
now = time.perf_counter


def fn(library, name, result, *args):
    f = getattr(library, name)
    f.restype, f.argtypes = result, args
    return f


H, CInt, U, Ptr = W.HANDLE, C.c_int, C.c_uint, C.c_void_p
get_dc = fn(u, "GetDC", H, H)
release_dc = fn(u, "ReleaseDC", CInt, H, H)
mem_dc = fn(gdi, "CreateCompatibleDC", H, H)
destroy_dc = fn(gdi, "DeleteDC", CInt, H)
remove_bitmap = fn(gdi, "DeleteObject", CInt, H)
select = fn(gdi, "SelectObject", H, H, H)
dib = fn(gdi, "CreateDIBSection", H, H, Ptr, U, Ptr, H, U)
copy_bits = fn(gdi, "BitBlt", CInt, H, CInt, CInt, CInt, CInt, H, CInt, CInt, U)
create_mutex = fn(kernel, "CreateMutexW", H, H, CInt, W.LPCWSTR)
wait_for = fn(kernel, "WaitForSingleObject", U, H, U)
unlock = fn(kernel, "ReleaseMutex", CInt, H)
close = fn(kernel, "CloseHandle", CInt, H)
window_at = fn(u, "WindowFromPoint", H, W.POINT)
ancestor = fn(u, "GetAncestor", H, H, U)
foreground = fn(u, "GetForegroundWindow", H)
# Set a pointer-sized signature for the helpers imported from Foreground-Touch.
fn(u, "GetWindowThreadProcessId", U, H, Ptr)
fn(u, "GetClientRect", CInt, H, Ptr)
fn(u, "ClientToScreen", CInt, H, Ptr)
fn(u, "GetWindowTextW", CInt, H, Ptr, CInt)
fn(u, "IsIconic", CInt, H)
fn(u, "IsWindowVisible", CInt, H)
fn(u, "GetDpiForWindow", U, H)


def cursor():
    p = W.POINT()
    require(u.GetCursorPos(C.byref(p)), "cursor unavailable")
    return p.x, p.y


def unlocked_mouse():
    return not any(u.GetAsyncKeyState(k) & 0x8000 for k in (1, 2, 4, 5, 6))


def guard(target):
    ft.guard(target)
    require(foreground() == target["hwnd"], "focus lost")


class Lease:
    """Same desktop-wide mutex as Foreground-Touch. Never take over a busy writer."""

    def __enter__(self):
        self.handle = create_mutex(None, False, r"Local\ForegroundTouchV1")
        require(self.handle, "cannot create input mutex")
        if wait_for(self.handle, 0) not in (0, 128):
            close(self.handle)
            raise RuntimeError("input already owned")
        self.origin = cursor()
        self.last = None
        return self

    def __exit__(self, *exc):
        try:
            if self.last and unlocked_mouse() and cursor() == self.last and not exc[0]:
                u.SetCursorPos(*self.origin)
        finally:
            unlock(self.handle)
            close(self.handle)


_live_capture = {}  # Local to the host process, keyed by exact foreground document.


class Capture:
    """Capture the visible client rectangle, not a background render or game API."""

    def __init__(self, target):
        self.t = target
        self.x, self.y, self.w, self.h = [target[k] for k in ("x", "y", "width", "height")]
        require(
            100 <= self.w <= 8192 and 100 <= self.h <= 8192 and self.w * self.h <= 33554432,
            f"unsupported capture size {self.w} x {self.h} (maximum 8192 per side, 32 Mi pixels)",
        )
        self.samples = [(x, y) for x in range(4, self.w, 75) for y in range(4, self.h, 75)]
        self.samples.extend([(self.w - 5, self.h - 5), (4, self.h - 5), (self.w - 5, 4)])
        self.dc = self.mem = self.obj = self.old = None

    def __enter__(self):
        u.SetThreadDpiAwarenessContext(Ptr(-4))
        try:
            self.dc = get_dc(None)
            require(self.dc, "desktop unavailable")
            self.mem = mem_dc(self.dc)
            require(self.mem, "cannot create capture context")
            hdr = (C.c_int32 * 12)(40, self.w, -self.h, 0x00200001)
            self.bits = Ptr()
            self.obj = dib(self.dc, C.byref(hdr), 0, C.byref(self.bits), None, 0)
            require(self.obj and self.bits, "cannot create capture bitmap")
            self.old = select(self.mem, self.obj)
            require(self.old, "cannot select capture bitmap")
            return self
        except Exception:
            self.__exit__()
            raise

    def __exit__(self, *args):
        if self.old:
            select(self.mem, self.old)
        if self.obj:
            remove_bitmap(self.obj)
        if self.mem:
            destroy_dc(self.mem)
        if self.dc:
            release_dc(None, self.dc)

    def grab(self, source=None):
        guard(self.t)
        require(all(ft.same(self.t, x, y) for x, y in self.samples), "target obscured")
        hwnd = self.t["hwnd"]
        if source is None:
            source = _live_capture.get((hwnd, self.t["pid"]), "display")
        if source == "client":
            dc = get_dc(hwnd)
            require(dc, "client DC unavailable")
            try:
                require(
                    copy_bits(self.mem, 0, 0, self.w, self.h, dc, 0, 0, 0xCC0020),
                    "client BitBlt failed",
                )
            finally:
                release_dc(hwnd, dc)
        elif source == "paint":
            require(
                fn(u, "PrintWindow", CInt, H, H, U)(hwnd, self.mem, 3),
                "Paint client capture failed",
            )
        else:
            require(source == "display", "unsupported capture source")
            require(
                copy_bits(self.mem, 0, 0, self.w, self.h, self.dc, self.x, self.y, 0x40CC0020),
                "BitBlt failed",
            )
        gdi.GdiFlush()
        raw = C.string_at(self.bits, self.w * self.h * 4)
        guard(self.t)
        return Image.frombytes("RGB", (self.w, self.h), raw, "raw", "BGRX")


class Mouse(C.Structure):
    _fields_ = [
        ("x", CInt),
        ("y", CInt),
        ("data", U),
        ("flags", U),
        ("time", U),
        ("extra", C.c_size_t),
    ]


class Event(C.Structure):
    _fields_ = [("type", U), ("mouse", Mouse)]


send_input = fn(u, "SendInput", U, U, C.POINTER(Event), CInt)
MOVE = 0x8000 | 0x4000 | 0x2000 | 1  # absolute, virtual desktop, no coalescing
DOWN, UP = 2, 4


def mouse_event(x, y, flags):
    return Event(0, Mouse(x, y, 0, flags, 0, 0))


def emit_mouse(*events):
    arr = (Event * len(events))(*events)
    n = send_input(len(arr), arr, C.sizeof(Event))
    if n != len(arr):
        if n and any(ev.mouse.flags & DOWN for ev in events[:n]):
            release = mouse_event(0, 0, UP)
            send_input(1, C.byref(release), C.sizeof(Event))
        raise RuntimeError(f"SendInput accepted {n}/{len(arr)} events")


# Generic foreground input. The Paint experiment used only mouse strokes,
# which made the adapter narrower than the MCP itself. These structures keep
# keyboard, wheel, and mouse events on the same SendInput stream.
class Keyboard(C.Structure):
    _fields_ = [("vk", C.c_ushort), ("scan", C.c_ushort), ("flags", U), ("time", U), ("extra", C.c_size_t)]


class InputUnion(C.Union):
    _fields_ = [("mouse", Mouse), ("keyboard", Keyboard)]


class InputEvent(C.Structure):
    _anonymous_ = ("body",)
    _fields_ = [("type", U), ("body", InputUnion)]


# ``ctypes`` caches a function pointer for a DLL export.  Calling ``fn`` on
# ``u.SendInput`` again would mutate the argtypes used by ``send_input`` above,
# making the mouse path expect ``InputEvent`` arrays.  Keep a separate user32
# handle for the generic-input signature so the two ABI views cannot overwrite
# one another.
send_input_any = fn(C.WinDLL("user32", use_last_error=True), "SendInput", U, U, C.POINTER(InputEvent), CInt)
KEYUP = 0x0002
UNICODE = 0x0004
WHEEL = 0x0800


def keyboard_event(vk=0, scan=0, flags=0):
    return InputEvent(1, InputUnion(keyboard=Keyboard(vk, scan, flags, 0, 0)))


def input_mouse_event(event):
    return InputEvent(0, InputUnion(mouse=event.mouse))


def wheel_event(delta):
    return InputEvent(0, InputUnion(mouse=Mouse(0, 0, int(delta), WHEEL, 0, 0)))


def emit_input(*events):
    arr = (InputEvent * len(events))(*events)
    n = send_input_any(len(arr), arr, C.sizeof(InputEvent))
    if n != len(events):
        raise RuntimeError(f"SendInput accepted {n}/{len(events)} events, winerror={C.get_last_error()}")


VK = {
    **{chr(ord("A") + i): 0x41 + i for i in range(26)},
    **{str(i): 0x30 + i for i in range(10)},
    "ENTER": 0x0D, "TAB": 0x09, "ESC": 0x1B, "SPACE": 0x20,
    "BACKSPACE": 0x08, "DELETE": 0x2E, "LEFT": 0x25, "UP": 0x26,
    "RIGHT": 0x27, "DOWN": 0x28, "HOME": 0x24, "END": 0x23,
    "CTRL": 0x11, "SHIFT": 0x10, "ALT": 0x12, "WIN": 0x5B,
    "PLUS": 0xBB, "MINUS": 0xBD, "F1": 0x70, "F2": 0x71, "F3": 0x72,
    "F4": 0x73, "F5": 0x74, "F6": 0x75, "F7": 0x76, "F8": 0x77,
    "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
}


def key_events(name, modifiers=()):
    key = VK.get(str(name).upper())
    if key is None:
        raise ValueError(f"unsupported key {name}")
    mods = [VK[str(m).upper()] for m in modifiers]
    return [*(keyboard_event(vk=m) for m in mods), keyboard_event(vk=key),
            keyboard_event(vk=key, flags=KEYUP), *(keyboard_event(vk=m, flags=KEYUP) for m in reversed(mods))]


def text_events(text):
    if not isinstance(text, str) or len(text) > 20000:
        raise ValueError("text must be a string of at most 20000 characters")
    events = []
    for char in text:
        code = ord(char)
        events.extend((keyboard_event(scan=code, flags=UNICODE), keyboard_event(scan=code, flags=UNICODE | KEYUP)))
    return events


@dataclass(frozen=True)
class Gesture:
    start: tuple[int, int]
    end: tuple[int, int]

    def path(self, count):
        (x, y), (a, b) = self.start, self.end
        return [
            (round(x + (a - x) * i / count), round(y + (b - y) * i / count))
            for i in range(count + 1)
        ]


def delay_until(deadline):
    remaining = deadline - now()
    if remaining > 0.001:
        time.sleep(remaining - 0.0004)
    while now() < deadline:
        pass


class Writer:
    """Run on one thread only. No keyboard injection, no activation of other windows."""

    def __init__(self, target, lease):
        self.t, self.lease = target, lease
        self.metrics = tuple(u.GetSystemMetrics(i) for i in (76, 77, 78, 79))
        self.touch_ready = False
        self.pending = False
        self.released_at = 0.0
        require(C.sizeof(Event) == 40, "requires 64-bit Python on Windows")

    def check(self, gesture):
        guard(self.t)
        require(
            self.metrics == tuple(u.GetSystemMetrics(i) for i in (76, 77, 78, 79)),
            "display configuration changed",
        )
        # Touch can be promoted to mouse. UP may already be submitted and still
        # pending in the OS queue. Never start the next drag while a button is down.
        if not unlocked_mouse() and now() - self.released_at < 0.015:
            while not unlocked_mouse() and now() - self.released_at < 0.030:
                time.sleep(0.0005)
            guard(self.t)
        require(unlocked_mouse(), "user button held")
        for x, y in gesture.path(12):
            require(
                4 <= x < self.t["width"] - 4 and 4 <= y < self.t["height"] - 4, "outside client"
            )
            require(ft.same(self.t, x, y), "gesture obstructed")
        require(not self.pending, "gesture already running")

    def absolute(self, xy):
        left_edge, t, w, h = self.metrics
        x, y = self.t["x"] + xy[0] - left_edge, self.t["y"] + xy[1] - t
        require(0 <= x < w and 0 <= y < h, "outside display")
        return mouse_event(int((x + 0.5) * 65536 / w), int((y + 0.5) * 65536 / h), MOVE)

    def mouse(self, gesture, ms=0, notify=None):
        self.check(gesture)
        a, b = self.absolute(gesture.start), self.absolute(gesture.end)
        down, up = mouse_event(0, 0, DOWN), mouse_event(0, 0, UP)
        begin = now()
        if ms == 0:
            # One call per complete gesture; never split the down/up across clients.
            emit_mouse(a, down, b, up)
            if notify:
                notify(
                    [gesture.start, gesture.end],
                    "click" if gesture.start == gesture.end else "drag",
                )
        else:
            require(0 < ms <= 250, "bad duration")
            emit_mouse(a, down)
            self.pending = True
            try:
                if notify:
                    notify([gesture.start], "move")
                path = gesture.path(max(1, min(12, ms // 4)))
                for i, xy in enumerate(path[1:], 1):
                    delay_until(begin + ms * 0.001 * i / (len(path) - 1))
                    guard(self.t)
                    require(ft.same(self.t, *xy), "gesture obstructed")
                    emit_mouse(self.absolute(xy))
                    if notify:
                        notify([xy], "move")
            finally:
                emit_mouse(up)
                self.pending = False
        end = now()
        self.released_at = end
        self.lease.last = (self.t["x"] + gesture.end[0], self.t["y"] + gesture.end[1])
        return begin, end

    def touch(self, gesture, ms=0):
        self.check(gesture)
        if not self.touch_ready:
            if not u.InitializeTouchInjection(1, 3):
                raise C.WinError(C.get_last_error())
            self.touch_ready = True
        p = gesture.start
        begin = now()
        ft.emit(self.t, [(0, p, 0x10006)])
        self.pending = True
        try:
            path = gesture.path(max(1, min(12, ms // 4)))
            for i, xy in enumerate(path[1:], 1):
                if ms:
                    delay_until(begin + ms * 0.001 * i / (len(path) - 1))
                guard(self.t)
                require(ft.same(self.t, *xy), "gesture obstructed")
                ft.emit(self.t, [(0, xy, 0x20006)])
                p = xy
            ft.emit(self.t, [(0, p, 0x40000)])
            self.pending = False
        finally:
            if self.pending:
                ft.emit(self.t, [(0, p, 0x48000)])
                self.pending = False
        self.released_at = now()
        return begin, self.released_at
