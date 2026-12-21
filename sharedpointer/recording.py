"""One operator-selected recording. Offline by default. Replay requires a fixed target."""

import argparse
import json
from pathlib import Path

from sharedpointer import protocol, region_tape, video
from sharedpointer.guards import require


def tools(replay=False):
    def tool(name, description, **fields):
        return dict(
            name=name,
            description=description,
            inputSchema=dict(type="object", properties=fields, additionalProperties=False),
        )

    result = [
        tool(
            "inspect_recording",
            "Check a local recording, its roles, gestures and any missing receipts.",
        ),
        tool(
            "export_video",
            "Export sampled window states with animated named cursors to H.264 MP4. "
            "Skips idle time. Requires samples. Never sends input.",
            fps=dict(type="integer", enum=[30, 60], default=60),
            duration_seconds=dict(type="integer", minimum=2, maximum=180),
        ),
    ]
    if replay:
        result.append(
            tool(
                "replay",
                "Send all recorded roles' gestures to the preselected foreground "
                "window once. This uses the physical mouse and can change the document.",
            )
        )
    return result


def bind(path, target=None, live=False):
    attempted = False

    def call(name, args):
        nonlocal attempted
        if name == "inspect_recording":
            header, commands, end = region_tape.load(path, allow_incomplete=True)
            return dict(
                status="complete" if end["complete"] else "incomplete",
                missing_receipts=end["missing_receipts"],
                roles=list(dict.fromkeys(e["role"] for e in commands)),
                gestures=len(commands),
                video_samples=header.get("video") is True and "sample_sha256" in end,
                replay_enabled=bool(target) and not attempted and end["complete"],
            )
        if name == "export_video":
            return video.export(path, **args)
        require(name == "replay" and target and not attempted, "replay is not armed")
        from sharedpointer import foreground

        window = foreground.current()
        require(target == (window["pid"], window["hwnd"]), "wrong foreground target")
        attempted = True
        try:
            count = region_tape.play(path, window, live=live)
        except Exception as exc:
            return dict(status="unknown", reason=f"{exc}. Inspect the window. Do not repeat.")
        return dict(status="sent", gestures=count, check="inspect the final window state")

    return call


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--pid", type=int, help="enable one replay on this process and window")
    parser.add_argument("--hwnd", type=lambda s: int(s, 0))
    parser.add_argument("--live", action="store_true", help="show named pointers during replay")
    parser.add_argument("--export", action="store_true", help="export once without starting MCP")
    args = parser.parse_args()
    if bool(args.pid) != bool(args.hwnd) or (args.live and not args.pid):
        parser.error("replay needs both --pid and --hwnd")
    path = args.file.resolve(strict=True)
    if args.export:
        if args.pid:
            parser.error("use --export without a replay target")
        print(json.dumps(video.export(path)))
        return
    target = (args.pid, args.hwnd) if args.pid else None
    protocol.serve("sharedpointer-recording", tools(bool(target)), bind(path, target, args.live))


if __name__ == "__main__":
    main()
