# SharedPointer MCP

SharedPointer MCP exposes generic computer-use input to multiple logical
agents that share one Windows foreground window. The MCP does not know which
application is open and does not prescribe a drawing tool, gesture recipe, or
task decomposition.

The host keeps an independent observation token, request receipt, and action
log for each `agent_id`. It accepts mouse movement, button events, wheel input,
keyboard events, hotkeys, and Unicode text. A single physical writer sends the
accepted sequence to Windows. This preserves deterministic ordering and makes
the result auditable. It does not create simultaneous native input streams in
one window.

## Current boundary

| Capability | Status |
| --- | --- |
| Multiple logical agents through one stdio MCP endpoint | Implemented and tested |
| Generic mouse, keyboard, wheel, and text input | Implemented and tested |
| Fresh screenshot token and visual precondition checks | Implemented and tested |
| Named logical-agent cursor and action recording | Implemented in the host |
| Replay and 60 FPS video export | Implemented in the host, subject to recording quality |
| Independent physical input streams in one native window | Not provided by this repository |
| Concurrent work in different windows | Delegated to the selected third-party runtime |

The repository separates two questions. SharedPointer is a generic
single-window MCP with a serialized physical writer. The `third_party`
submodules are runnable comparison candidates for stronger concurrency models.
Their tested behavior and limits are recorded in
[`docs/third-party-cua-tests.md`](docs/third-party-cua-tests.md).

## Install the host

On Windows with Python 3.12:

```powershell
py -3.12 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -e ".[video]"
& $py -m sharedpointer.host --policy open --agents ALPHA,BRAVO --print-config
```

Start one shared MCP endpoint with:

```powershell
& $py -m sharedpointer.endpoint --shared
```

Every `observe`, `click`, `drag`, and `input` call in shared mode includes an
`agent_id`. An agent must observe immediately before using a single-use token.
The `input` tool is the generic escape hatch for application-specific work.
For example, an agent can select a brush, type text, use a shape tool, or apply
a fill by sending the same mouse and keyboard events a human would send.

## Recording and replay

The host records agent identity, request order, timestamps, input events,
receipts, and frame evidence. Export a recording with:

```powershell
& $py -m sharedpointer.recording --file run.jsonl --export
```

The video exporter accepts `fps=60` and removes scheduling idle time from the
export timeline. Replay requires the same target process, window handle,
client size, DPI, and initial document state. A replay file cannot prove that
an application accepted an action when the resulting visual evidence is
ambiguous.

## Verification

Run the host tests with:

```powershell
& $py -m unittest discover -s tests -v
& $py -m sharedpointer.contract --check
```

The third-party submodules and their local test commands are documented in
[`THIRD_PARTY.md`](THIRD_PARTY.md). Their pinned revisions are recorded in
[`.gitmodules`](.gitmodules) and are intentionally kept as unmodified
upstream source trees.

## Security

All input is local desktop input under the current Windows user. Read
[`SECURITY.md`](SECURITY.md) before connecting an agent to a valuable desktop
or document.

