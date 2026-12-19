# Paint example — scheduling and cursor ablations

For the general controller see [coordination, replay and export](ablation.md). The following experiment applies only to the Paint demonstration. The general broker receives individual clicks and drags.

## Optional desktop demo

On a Windows desktop with a supported Microsoft Paint layout, `Quick-Test.cmd` starts a short, real foreground session in a fresh Paint document. `Live-J16.cmd` uses the full illustration. Both use twelve fixed contributors through MCP. They take control of the real mouse. Keep the desktop clear and hold Esc to interrupt. Check the printed job name and use the same data root for subsequent commands.

```powershell
python -m sharedpointer.paint.atlas.repeat_plate --job JOB_NAME --verify-only
python -m sharedpointer.paint.export_client JOB_NAME smooth --duration 46 --fps 60
```

The first command validates a saved session offline. Removing `--verify-only` starts a real replay. The second command exports a demonstration through MCP using Node.js and FFmpeg. The Paint-specific `sharedpointer-video` endpoint can list completed jobs. Generic recordings use `sharedpointer-recording`.

## Reproduce

Run these commands from a checkout with Python dependencies installed and Node.js on PATH.

```powershell
python -m benchmarks.ablate
python -m benchmarks.ablate --full
```

The first command uses 35 strokes without requiring Microsoft fonts. The full workload uses the locally installed Windows fonts for the J-16 illustration. The experiment creates a temporary white canvas, starts twelve stdio clients with separate MCP servers, checks receipts and then runs the planner and cursor engine. No window handle, mouse, API key, model or screen recording is needed. The clients use fixed plans. This measures the scheduler and the offline renderer, not model concurrency or application throughput.

The [reference run](ablation.json) used 64-bit Windows 11, CPython 3.12.10, Pillow 13.0.0 and Node.js 24.13.0. Its 12 proposals contain 5,021 strokes and 156,752 vertices in two layers. The workload hash includes every ordered path and color by role. It excludes tokens, timestamps and process IDs. It matched the earlier live drawing on this machine. Fonts can change the generated paths. Compare the hash before comparing numbers across computers.

## When does everyone get a turn?

Each variant must preserve the original two layers, each participant's complete path sequence and every request association. The wait is the number of **other strokes** emitted before the last role starts each layer. No time in milliseconds is inferred.

| Policy | Batches | Role switches | Color switches | First-layer wait | Second-layer wait | Mean spread |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| New default | 1,276 | 344 | 1,122 | 32 | 88 | 27.79 pp |
| Previous default | 1,276 | 330 | 1,149 | 97 | 185 | 27.70 pp |
| Complete each role in sequence | 1,276 | 23 | 1,145 | 1,699 | 2,486 | 88.88 pp |
| One batch every turn | 1,276 | 1,219 | 1,005 | 32 | 88 | 26.47 pp |
| Disable batching | 5,021 | 1,026 | 1,630 | 11 | 11 | 11.68 pp |

Spread is the difference in percentage points between the most and least complete roles in the current layer, averaged after each stroke. Work per stroke varies. This metric can favor policies that send many short paths. Switching counts compare adjacent batches and exclude the initial color choice.

The new default permits one batch per role on its first turn in each layer. It then restores the existing weighted scheduler with up to five groups per turn. This cuts the time to first participation measured in strokes while adding 14 role switches in this run. Single-batch turns throughout have similar initial waits and 875 more switches. Removing batching gives the best spread but nearly quadruples the number of input batches. Sharing a mouse makes cross-window travel and changes of the active tool observable, so we kept batching.

All 12 cyclic rotations of the tie-break order were tested. The last first-layer participant waited 27–33 strokes with the new default, 97–128 with the previous default and 1,528–1,864 under serial execution. Rotations change tie-breaking, not OS arrival times. They do not cover every permutation. Unversioned jobs keep the original schedule for replay, verification and resume.

## Why a 60 fps file can look choppy

All runs use the same new schedule and a 46-second, 60 fps output timeline. The measurement samples the production integer cursor positions from seconds 2 to 43, excluding the end. The underlying trajectory uses 160 samples per second. Ink is revealed on a separate 360 Hz timeline. The benchmark reads positions directly, before video compression.

| Change | Frames/s with motion | Mean moving pointers/frame | P95 change in velocity (px/frame²) | P95 offset from raw (px) |
| --- | ---: | ---: | ---: | ---: |
| Default | 60 | 11.81 | 12.00 | 67.03 |
| Remove smoothing | 60 | 11.95 | 65.03 | 0 |
| Preserve global stroke order | 60 | 8.79 | 7.07 | — |
| Hold positions at 11 Hz | 11 | 2.20 | 124.06 | 158.81 |

A frame counts as moving if any cursor changes integer coordinates. Velocity change is the Euclidean norm of the second difference of positions, pooled over pointers and sampled frames. The offset compares each cursor to its unfiltered track at the same time. The ordered version has different timing, so the offset is omitted. A stationary cursor scores zero velocity change. This metric alone cannot rank presentation quality.

The 11 Hz case is a controlled sample-and-hold simulation. Actual captures have irregular timing. Smoothing reduces visible jumps but can put the displayed cursor away from the raw position, especially during long travel. It never changes the input sent to Paint. Use the live samples and journal for chronology. The retimed video is a presentation.
