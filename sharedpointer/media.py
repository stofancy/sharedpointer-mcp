"""Common FFmpeg process, stream and decode checks for local MP4 export."""

import os
import re
import shutil
import subprocess
from pathlib import Path


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def local(root, name):
    p = (root / name).resolve()
    need(p.is_relative_to(root.resolve()), "file is outside the recording")
    return p


def ffmpeg():
    configured = os.environ.get("FFMPEG")
    if configured:
        if not Path(configured).is_file():
            raise ValueError("FFMPEG must point to an existing executable.")
        return str(Path(configured).resolve())
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError) as exc:
        raise ValueError("Install the video extra or set FFMPEG to the FFmpeg executable.") from exc


def run(cmd, *, timeout=480, **kw):
    p = subprocess.run(
        cmd,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=timeout,
        capture_output=True,
        **kw,
    )
    if p.returncode:
        raise RuntimeError(
            (p.stderr or p.stdout)[-1450:].decode("utf8", "replace") or "encoder failed"
        )
    return p.stdout.decode("utf8", "replace")


def encode(args, chunks, tmp):
    with (tmp / "encode.log").open("wb") as err:
        proc = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=err,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            try:
                with proc.stdin:
                    for chunk in chunks:
                        proc.stdin.write(chunk)
            except BrokenPipeError:
                if proc.poll() is None:
                    proc.wait(timeout=5)
            if proc.wait(timeout=120):
                raise RuntimeError((tmp / "encode.log").read_text(errors="replace")[-1250:])
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def verify(ff, output, frames):
    status = run(
        [
            ff,
            "-hide_banner",
            "-nostats",
            "-loglevel",
            "error",
            "-xerror",
            "-progress",
            "pipe:1",
            "-threads",
            "6",
            "-i",
            str(output),
            "-map",
            "0:v:0",
            "-f",
            "null",
            "-",
        ]
    )
    got = re.findall(r"^frame=(\d+)", status, flags=re.M)
    need(
        got and int(got[-1]) == frames and "progress=end" in status, "decoded frame count mismatch"
    )
