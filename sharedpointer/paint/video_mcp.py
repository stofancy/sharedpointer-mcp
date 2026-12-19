"""Local export-only MCP for completed Paint jobs. No process or desktop control tools."""

from sharedpointer.channel import ROLE, read
from sharedpointer.paint.media_export import export, local, need, tool
from sharedpointer.paths import PAINT as HERE


def listing():
    result = []
    for atlas in [True, False]:
        parent = HERE / "atlas" / "jobs" if atlas else HERE / "jobs"
        if not parent.is_dir():
            continue
        for p in sorted(parent.iterdir(), key=lambda v: v.name):
            if (
                not ROLE.fullmatch(p.name)
                or not p.is_dir()
                or p.resolve().parent != parent.resolve()
            ):
                continue
            try:
                if atlas:
                    summary = read(local(p, "result.json"))
                    folder = local(p, summary["folder"])
                else:
                    folder = p
                manifest = read(local(p, folder / "manifest.json"))
                if manifest.get("app") != "mspaint.exe":
                    continue
                modes = ["smooth"]
                if (folder / "actual/frames.jsonl").is_file():
                    modes.append("live")
                result.append(
                    dict(
                        job=p.name,
                        layout="atlas" if atlas else "classic",
                        modes=modes,
                        strokes=manifest["strokes"],
                    )
                )
            except (KeyError, OSError, ValueError, TypeError):
                continue
    return result


def schema():
    t = tool(False)
    t["inputSchema"]["properties"]["layout"] = dict(
        type="string", enum=["atlas", "classic"], default="atlas"
    )
    return [
        dict(
            name="list_recordings",
            description="List completed local Paint sessions eligible for MP4 export.",
            inputSchema=dict(type="object", properties={}, additionalProperties=False),
        ),
        t,
    ]


def call(method, args):
    need(isinstance(args, dict), "object required")
    if method == "list_recordings" and not args:
        return dict(recordings=listing())
    need(method == "export_video", "unknown tool")
    args = args.copy()
    job = args.pop("job", "")
    layout = args.pop("layout", "atlas")
    need(
        isinstance(job, str) and ROLE.fullmatch(job) and layout in ("atlas", "classic"),
        "invalid job name or layout",
    )
    root = HERE / "atlas" if layout == "atlas" else HERE
    return export(root / "jobs" / job, args, layout == "atlas")


def main():
    from sharedpointer import protocol

    protocol.serve("sharedpointer-video", schema(), call)


if __name__ == "__main__":
    main()
