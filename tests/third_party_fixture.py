"""Small generic Windows GUI fixture for third-party computer-use tests.

The window has two independently labelled buttons and an event log. Each click
appends the label and a high-resolution timestamp to an evidence JSONL file.
No computer-use-specific API is used by the fixture.
"""

from __future__ import annotations

import json
import os
import time
import tkinter as tk
from pathlib import Path


OUTPUT = Path(os.environ.get("CUA_FIXTURE_LOG", "third_party/.tools/fixture-events.jsonl"))


class Fixture:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("SharedPointer Third-Party Fixture")
        root.geometry("800x500")
        root.minsize(640, 400)
        self.text = tk.Text(root, width=90, height=18)
        self.text.pack(fill="both", expand=True, padx=12, pady=(12, 4))
        controls = tk.Frame(root)
        controls.pack(fill="x", padx=12, pady=(4, 12))
        for label in ("AGENT_A", "AGENT_B"):
            tk.Button(
                controls,
                text=label,
                width=20,
                height=3,
                command=lambda value=label: self.record(value),
            ).pack(side="left", padx=8)
        tk.Button(controls, text="RESET", width=20, height=3, command=self.reset).pack(
            side="right", padx=8
        )
        self.record("READY")

    def record(self, label: str) -> None:
        now = time.perf_counter_ns()
        wall = time.time_ns()
        row = {"label": label, "perf_ns": now, "wall_ns": wall}
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with OUTPUT.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
        self.text.insert("end", f"{label} {wall}\n")
        self.text.see("end")

    def reset(self) -> None:
        self.text.delete("1.0", "end")
        OUTPUT.unlink(missing_ok=True)
        self.record("RESET")


def main() -> None:
    root = tk.Tk()
    Fixture(root)
    root.mainloop()


if __name__ == "__main__":
    main()
