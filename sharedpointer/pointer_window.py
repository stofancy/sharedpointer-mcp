"""Tiny click-through Win32 windows. No input, desktop capture, or system cursor changes."""

from __future__ import annotations

import ctypes as C
from ctypes import wintypes as W

from sharedpointer.winio import (
    CInt,
    H,
    Ptr,
    U,
    destroy_dc,
    dib,
    fn,
    mem_dc,
    remove_bitmap,
    select,
    u,
)

create = fn(
    u, "CreateWindowExW", H, U, W.LPCWSTR, W.LPCWSTR, U, CInt, CInt, CInt, CInt, H, H, H, Ptr
)
destroy = fn(u, "DestroyWindow", CInt, H)
show = fn(u, "ShowWindow", CInt, H, CInt)
position = fn(u, "SetWindowPos", CInt, H, H, CInt, CInt, CInt, CInt, U)
update = fn(u, "UpdateLayeredWindow", CInt, H, H, Ptr, Ptr, H, Ptr, U, Ptr, U)
peek = fn(u, "PeekMessageW", CInt, Ptr, H, U, U, U)
dispatch = fn(u, "DispatchMessageW", C.c_ssize_t, Ptr)
flush = fn(C.WinDLL("dwmapi"), "DwmFlush", CInt)


def messages():
    m = W.MSG()
    while peek(C.byref(m), None, 0, 0, 1):
        dispatch(C.byref(m))


def checked(result):
    if not result:
        raise C.WinError(C.get_last_error())
    return result


class Window:
    def __init__(self, exclude=False):
        # WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW |
        # WS_EX_NOACTIVATE | WS_EX_TOPMOST. Never own or subclass the target.
        self.h = checked(
            create(0x080800A8, "STATIC", "", 0x80000000, 0, 0, 1, 1, None, None, None, None)
        )
        if exclude:
            try:
                checked(fn(u, "SetWindowDisplayAffinity", CInt, H, U)(self.h, 0x11))
            except Exception:
                destroy(self.h)
                raise
        self.visible = False
        self.last = None

    def put(self, shape, xy, alpha=255, clip=None):
        w, h, hx, hy, data = shape
        x, y = xy[0] - hx, xy[1] - hy
        x0 = y0 = 0
        if clip:
            left_edge, t, r, b = clip
            x0, y0 = max(left_edge - x, 0), max(t - y, 0)
            right, bottom = min(w, r - x), min(h, b - y)
        else:
            right, bottom = w, h
        cw, ch = right - x0, bottom - y0
        if cw <= 0 or ch <= 0:
            return self.hide()
        here = (x + x0, y + y0)
        key = (id(shape), x0, y0, cw, ch, alpha)
        if self.last != key:
            dc = checked(mem_dc(None))
            try:
                bits = Ptr()
                hdr = (C.c_int32 * 12)(40, w, -h, 0x00200001)
                bmp = checked(dib(dc, C.byref(hdr), 0, C.byref(bits), None, 0))
                old = None
                try:
                    old = checked(select(dc, bmp))
                    C.memmove(bits, data, len(data))
                    pt = W.POINT(*here)
                    size = W.SIZE(cw, ch)
                    src = W.POINT(x0, y0)
                    blend = (C.c_ubyte * 4)(0, 0, alpha, 1)
                    checked(
                        update(
                            self.h,
                            None,
                            C.byref(pt),
                            C.byref(size),
                            dc,
                            C.byref(src),
                            0,
                            C.byref(blend),
                            2,
                        )
                    )
                finally:
                    if old:
                        select(dc, old)
                    remove_bitmap(bmp)
            finally:
                destroy_dc(dc)
            self.last = key
            self.shape = shape
        elif self.here != here:
            checked(position(self.h, None, *here, 0, 0, 0x0015))
        self.here = here
        if not self.visible:
            show(self.h, 8)  # SW_SHOWNA
            self.visible = True

    def hide(self):
        if self.visible:
            show(self.h, 0)
        self.visible = False

    def close(self):
        if self.h:
            destroy(self.h)
            self.h = None
        self.visible = False
