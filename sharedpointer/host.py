"""Generic foreground-only multi-client mouse host. Does not start any model."""

import argparse
import json
import math
import sys
import tempfile
import time
from pathlib import Path

from sharedpointer import channel, region_tape
from sharedpointer import foreground as ft
from sharedpointer.broker import Broker, Frame, RegionPolicy
from sharedpointer.guards import require
from sharedpointer.live import rendering, send_gesture
from sharedpointer.winio import (
    Capture, Lease, Writer, cursor, guard, now, unlocked_mouse, emit_input,
    input_mouse_event, mouse_event, key_events, text_events, wheel_event,
    DOWN, UP,
)


def serve(
    target,
    regions,
    root,
    seconds,
    duration,
    stop=None,
    event=None,
    opened=None,
    on_capture=None,
    record=None,
    live=False,
    video=False,
    agents=None,
    open_policy=False,
):
    """Run one broker for logical agents, with optional spatial ownership."""

    def output(e):
        if e["event"] == "reply":
            print(e["role"], e["status"], e.get("reason", ""), flush=True)

    roles = tuple(agents or regions)
    channel.validate_roles(roles)
    with Lease() as lease, Capture(target) as cap, rendering(target, live) as pointers:
        guard(target)
        w = Writer(target, lease)

        def act(start, end, role, request):
            return send_gesture(w, pointers, role, request, start, end, duration)

        def act_input(events, role, request):
            """Execute the generic MCP input sequence without an app adapter."""
            guard(target)
            require(unlocked_mouse(), "physical mouse active")
            flags = {
                ("left", "down"): DOWN, ("left", "up"): UP,
                ("right", "down"): 8, ("right", "up"): 16,
                ("middle", "down"): 32, ("middle", "up"): 64,
            }
            emitted = []
            last = None
            path = []
            for event in events:
                kind = event.get("kind")
                if kind in {"move", "down", "up", "click", "wheel"}:
                    x, y = event["at"]
                    last = (round(x * (target["width"] - 1)), round(y * (target["height"] - 1)))
                    path.append(last)
                    move = w.absolute(last)
                    emitted.append(input_mouse_event(move))
                if kind in {"down", "up"}:
                    emitted.append(input_mouse_event(mouse_event(0, 0, flags[(event.get("button", "left"), kind)])))
                elif kind == "click":
                    button = event.get("button", "left")
                    emitted.extend((
                        input_mouse_event(mouse_event(0, 0, flags[(button, "down")])),
                        input_mouse_event(mouse_event(0, 0, flags[(button, "up")])),
                    ))
                elif kind == "wheel":
                    emitted.append(wheel_event(event.get("delta", 0)))
                elif kind == "key":
                    emitted.extend(key_events(event["key"], event.get("modifiers", [])))
                elif kind == "text":
                    emitted.extend(text_events(event.get("text", "")))
                elif kind != "move":
                    raise ValueError("unknown input event")
            began = now()
            # Preserve the caller's event order and expose acknowledged motion to
            # the live cursor layer. The small pacing interval makes a long
            # drawing sequence visible as a drawing action in Paint and in video.
            for low_level in emitted:
                emit_input(low_level)
                time.sleep(0.0007)
            sent = now()
            if pointers and path:
                pointers.sent(role, request, [path], kind="input")
            if last is not None:
                w.last = sent
                w.lxy = lease.last = (target["x"] + last[0], target["y"] + last[1])
                w.released_at = sent
            return began, sent

        # A click in one panel can change another one. Resample before any subsequent input.
        logger = event or output
        if record:
            policy = region_tape.Recorder(record, regions, target, duration, logger, video=video)
            logger = policy.record
        else:
            policy = RegionPolicy(None if open_policy else regions, (target["width"], target["height"]))
        clean = False
        broker = Broker(
            root,
            roles,
            policy,
            act,
            logger,
            perform_input=act_input,
            ttl=900.0,
            queue_limit=900.0,
        )
        try:
            channel.publish(root, roles)
            if opened:
                opened()
            end = now() + seconds
            origin = cursor()
            while now() < end:
                guard(target)
                if pointers:
                    pointers.check()
                require(unlocked_mouse() or now() - w.released_at < 0.04, "physical mouse active")
                if now() - w.released_at > 0.15:
                    require(math.dist(cursor(), lease.last or origin) < 12, "user pointer moved")
                if stop is not None and stop():
                    break
                if not broker.pending and not broker.ready:
                    broker.receive()
                    if not broker.ready:
                        time.sleep(0.012)
                        continue
                ts = now()
                frame = Frame(ts, cap.grab())
                broker.tick(frame)
                if on_capture:
                    on_capture(frame, broker.start)
                time.sleep(0.008)
            clean = True
        finally:
            try:
                broker.close()
            finally:
                channel.publish(root, [])
                if record:
                    policy.finish(clean)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int)
    parser.add_argument("--hwnd", type=lambda v: int(v, 0))
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="print one independent Codex MCP configuration per region and exit",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="show named cursors for accepted gestures in a live or replay session",
    )
    parser.add_argument(
        "--video",
        action="store_true",
        help="with --record, also save full-window samples for offline MP4 export",
    )
    parser.add_argument(
        "--regions", type=Path, help="normalized [left,top,right,bottom] per client"
    )
    parser.add_argument(
        "--agents", help="comma-separated logical agent IDs for --policy open"
    )
    parser.add_argument(
        "--policy", choices=("regions", "open"), default="regions",
        help="spatial ownership policy, or open shared-window policy",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record", type=Path, help="save actions and screen checks to a new file")
    mode.add_argument(
        "--replay",
        type=Path,
        help="replay a complete foreground region recording without idle gaps",
    )
    parser.add_argument(
        "--seconds", type=int, default=180, choices=range(10, 901), metavar="10..900"
    )
    parser.add_argument("--delay", type=int, default=5, choices=range(0, 31), metavar="0..30")
    parser.add_argument("--hold-ms", type=int, default=20, choices=range(0, 251), metavar="0..250")
    args = parser.parse_args()
    if args.video and (not args.record or args.print_config):
        parser.error("--video requires --record in a live session")
    if args.replay and (args.print_config or args.regions or args.agents or args.policy == "open"):
        parser.error("use --replay without --print-config or --regions")
    if not args.regions and not args.replay and args.policy == "regions":
        parser.error("provide --regions, or use --policy open --agents A,B")
    if args.policy == "open" and args.regions:
        parser.error("--policy open uses --agents and does not take --regions")
    regions = json.loads(args.regions.read_text(encoding="utf-8-sig")) if args.regions else {}
    require(isinstance(regions, dict), "need client rectangles")
    if args.policy == "open":
        agents = [x.strip() for x in (args.agents or "").split(",") if x.strip()]
        if not agents:
            parser.error("--policy open requires --agents A,B")
        channel.validate_roles(agents)
    else:
        agents = list(regions)
    if args.print_config:
        if args.policy == "open":
            print("[mcp_servers.sharedpointer]\ncommand = " + json.dumps(sys.executable))
            print("args = [\"-m\", \"sharedpointer.endpoint\", \"--shared\"]")
            return
        channel.validate_roles(regions)
        RegionPolicy(regions, (4096, 4096))
        for role in regions:
            cfg = dict(
                command=sys.executable, args=["-m", "sharedpointer.endpoint", "--region", role]
            )
            print("# " + role + "\n[mcp_servers.pointer_" + role + "]")
            for k, v in cfg.items():
                print(k + " = " + json.dumps(v, ensure_ascii=False))
            print()
        return
    if not args.pid or not args.hwnd:
        parser.error("--pid and --hwnd are required to start a host")
    print("Switch to the authorized target. The host never activates it for you.", flush=True)
    require(0 <= args.delay <= 30, "invalid delay")
    if args.delay:
        print("Waiting", args.delay, "seconds for foreground hand-off", flush=True)
        time.sleep(args.delay)
    t = ft.current()
    require((t["pid"], t["hwnd"]) == (args.pid, args.hwnd), "wrong foreground target")
    if args.replay:
        region_tape.play(args.replay, t, live=args.live)
        return
    channel.LINK.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=channel.LINK.parent, prefix="sharedpointer-") as td:
        serve(
            t,
            regions,
            Path(td) / "session",
            args.seconds,
            args.hold_ms,
            record=args.record,
            live=args.live,
            video=args.video,
            agents=agents,
            open_policy=args.policy == "open",
        )


if __name__ == "__main__":
    main()
