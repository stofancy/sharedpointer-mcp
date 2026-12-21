# Third-party software

This repository keeps three upstream computer-use projects as source
submodules for reproducible local comparison. SharedPointer does not modify
their code and does not wrap them in an application-specific adapter.

| Submodule | Pinned revision | Local purpose |
| --- | --- | --- |
| [`cua-driver`](third_party/cua-driver) | `cua-driver-rs-v0.81.1` | Generic Windows computer-use driver with window targeting and session-level instrumentation |
| [`parallel-cua`](third_party/parallel-cua) | `v0.8.0` | Concurrent Windows input and MCP/OpenAI/Anthropic integrations |
| [`agent-control-fabric`](third_party/agent-control-fabric) | `main` at `e6103f8` | Cross-process resource locking and agent control-plane coordination |

The first two projects have a released tag selected above. Agent Control
Fabric has no release tag in the upstream repository, so the current `main`
revision is pinned explicitly. The exact revisions are part of the parent
repository commit and can be restored with `git submodule update --init
--recursive`.

## Local environments

The project-local ignored environments are:

```text
third_party/.venvs/parallel-cua
third_party/.venvs/acf
third_party/.tools/cua-driver
```

The Cua Driver binary is installed at
`third_party/.tools/cua-driver/bin/cua-driver.exe` and is not committed.
Its telemetry was disabled for this local test run. Reinstall it with the
upstream installer if the ignored directory is removed.

## Licenses and attribution

Each submodule retains its upstream license and notices. Review the license in
the submodule before redistributing a build that bundles its code or binaries.
The host itself uses the MIT + NO CLAUDE License (MITNC-1.0) in [`LICENSE`](LICENSE).

Other runtime dependencies are CPython, Pillow, optional imageio-ffmpeg, and
the Windows APIs used by the host. No Microsoft application files, fonts,
recorded desktop sessions, or task-specific artwork are committed here.
