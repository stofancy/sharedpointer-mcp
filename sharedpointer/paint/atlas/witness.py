"""Sample only the verified Paint client while this host owns the document."""

import json
import threading

from sharedpointer import foreground as ft
from sharedpointer.winio import Capture, now


class Witness:
    def __init__(self, rec):
        self.rec = rec
        self.target = rec.p.t.copy()
        self.root = rec.root / "actual"
        self.root.mkdir()
        self.end = threading.Event()
        self.worker = threading.Thread(target=self.sample, name="paint-window-samples", daemon=True)
        self.worker.start()

    def close(self):
        self.end.set()
        self.worker.join(timeout=5)

    def sample(self):
        try:
            with (
                (self.root / "frames.jsonl").open("x", encoding="utf8", buffering=1) as log,
                Capture(self.target) as cap,
            ):
                n = 0
                original = self.target["title"].lstrip("* ")
                while not self.end.is_set():
                    tick = now()
                    try:
                        a = ft.current()
                        if (
                            a["hwnd"] != self.target["hwnd"]
                            or a["pid"] != self.target["pid"]
                            or a["title"].lstrip("* ") != original
                        ):
                            break
                        self.target["title"] = a["title"]
                        # Human evidence includes the visible cursors. The host's
                        # separate verification and MCP screenshots do not.
                        frame = cap.grab("display")
                        t = round(now() - self.rec.first, 6)
                        submitted = self.rec.p.n
                        name = f"{n:05d}.jpg"
                        frame.save(self.root / name, quality=92, subsampling=0)
                        print(
                            json.dumps(
                                dict(
                                    t=t,
                                    file=name,
                                    hwnd=a["hwnd"],
                                    pid=a["pid"],
                                    sent_at_capture=submitted,
                                )
                            ),
                            file=log,
                        )
                        n += 1
                    except RuntimeError:
                        # Reject any sample with a partial obstruction or a title change.
                        pass
                    self.end.wait(max(0.005, 0.2 - (now() - tick)))
        except Exception as err:
            (self.root / "warning.txt").write_text(str(err), encoding="utf8")
