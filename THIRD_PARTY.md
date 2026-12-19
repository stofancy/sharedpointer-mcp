# Provenance and third-party software

SharedPointer grew out of local Windows input experiments. The broker, foreground checks, Paint adapter, cursor renderer, path planner and example drawing plans were developed in this project with assistance from OpenAI Codex. The twelve plans are fixed inputs. Running them does not launch models.

## Related work and interface references

- [AgentMouse](https://github.com/Mint-hfut/AgentMouse/tree/17869f0d07c15da2371121f936ea6653791a0541) (Apache-2.0) and [Trope CUA](https://github.com/tropeai/trope-cua/tree/3a1fbf0917fad13ec1ed73296d8770c5bb457e59) (MIT) were investigated as approaches to Windows computer use. They informed the questions about foreground control and independent pointers. SharedPointer includes neither project's code, binaries or assets.
- [MCP stdio](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports), [lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle) and [tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) describe the wire protocol implemented here. The servers use the Python standard library, without a separate MCP SDK.
- [Win32 SendInput](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-sendinput), GDI and layered windows provide the underlying platform interfaces. The small foreground and touch helpers come from the project's earlier Foreground-Touch prototype.

## Runtime

| Component | Use | Upstream license |
| --- | --- | --- |
| [CPython](https://docs.python.org/3/license.html) | Runtime and ctypes | PSF license and accompanying notices |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | Capture conversion, image comparisons, text and sprite rasterization | MIT-CMU and notices for its packaged libraries |
| [Node.js](https://github.com/nodejs/node/blob/main/LICENSE) | Optional smooth export and motion benchmark, built-in modules only | MIT and bundled component notices |
| [FFmpeg](https://ffmpeg.org/legal.html) | Optional encoding and verification through a separate process | Depends on the build and enabled codecs. Check the actual binary before redistributing it |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg/blob/main/LICENSE) | Optional way to install an FFmpeg executable | BSD-2-Clause for the Python wrapper. FFmpeg retains its own terms |

Windows, Microsoft Paint and installed fonts including Microsoft YaHei, Consolas and Arial are supplied by the user. The repository contains no Microsoft application files, font files or recorded desktop sessions. The J-16 example is a hand-planned illustration assembled from drawing primitives. It is not an engineering drawing. The video exporter uses window images from your own recording. Check their contents and rights before distributing output.

## Development tools

The build uses [setuptools](https://github.com/pypa/setuptools/blob/main/LICENSE) (MIT). Code formatting uses [Ruff](https://github.com/astral-sh/ruff/blob/main/LICENSE) (MIT) and [Prettier](https://github.com/prettier/prettier/blob/main/LICENSE) (MIT). CI uses official GitHub Actions for [checkout](https://github.com/actions/checkout), [Python](https://github.com/actions/setup-python) and [Node.js](https://github.com/actions/setup-node). These tools are not vendored.
