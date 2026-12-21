# Third-party computer-use test record

These checks were run on Windows from the repository root after the three
submodules were pinned. They are capability probes, not claims that every
application behaves identically.

## Cua Driver

Install location: `third_party/.tools/cua-driver`.

Observed results:

- `cua-driver --version` returned `cua-driver 0.81.1`.
- `cua-driver doctor` passed binary, attached desktop, UI Automation, and
  visible-window checks.
- `cua-driver test --json` passed its screen-read and pointer self-tests.
- `cua-driver list-tools` exposed generic click, drag, keyboard, text,
  screenshot, cursor, session, and recording tools.

The driver has the richest session instrumentation of the three candidates.
Its public model can target a window and associate actions with a session. The
test does not establish simultaneous native input in one window. Background
input can still be rejected when another window occludes the target, in which
case the driver recommends foreground delivery.

## Parallel CUA

Environment: `third_party/.venvs/parallel-cua`.

Command and result:

```text
python -m pytest -q third_party/parallel-cua/tests
34 passed, 4 warnings in 8.58s
```

The source uses Windows `SendInput` through one shared concurrent controller.
It can interleave or schedule input streams, but the tested API does not expose
per-agent cursor identities, leases, or a same-window conflict policy. It is a
useful input backend and MCP integration reference. Application-level
interference remains the caller's responsibility.

## Agent Control Fabric

Environment: `third_party/.venvs/acf`.

Command and result:

```text
python -m unittest discover -s third_party/agent-control-fabric/tests -v
Ran 286 tests in 5.308s
OK (skipped=2)
```

The relevant passing tests are
`test_different_windows_can_run_in_parallel` and
`test_same_window_is_serialized`. The upstream design uses a cross-process
`ResourceLock`, so agents targeting different windows can run concurrently,
while requests targeting the same window are deliberately serialized. This is
the clearest tested arbitration model, but it does not provide simultaneous
independent native cursors inside one window.

## Interpretation

None of these three projects satisfies the strongest interpretation of
“sixteen agents independently operate the same native window at the same
instant without interference.” Cua Driver provides the best observability and
window/session controls. Parallel CUA provides the most direct concurrent
input experiment. Agent Control Fabric provides the strongest explicit
same-window safety rule. The correct next experiment is to combine a generic
fixture window with each project's own public API and measure ordering,
occlusion, and visual interference rather than infer concurrency from queued
requests.

## Same-window fixture probe

A generic Tk fixture was used so the test did not depend on Paint or another
application adapter. It exposes `AGENT_A`, `AGENT_B`, and `RESET` buttons and
writes the label of every received click to a JSONL file.

Two independent persistent Cua Driver MCP sessions each selected the fixture,
observed it, and submitted a click at the same time. Both calls returned
`Sent`, but the fixture recorded two `AGENT_A` events. The requested `AGENT_B`
event was not observed. This is a reproducible same-window input collision.

Parallel CUA's `ConcurrentInputController.run_parallel_streams` accepted two
streams and reported `ok: true` for both. With the fixture in the foreground,
the two streams targeted the A and B button coordinates concurrently, while
only one `AGENT_A` event reached the fixture. The other click was lost or
redirected during the shared pointer transition.

These probes demonstrate why an API-level “parallel” result cannot be treated
as proof that a native window received independent simultaneous agents. The
same-window arbitration policy remains the key missing capability.
