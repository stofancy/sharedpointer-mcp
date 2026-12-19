# SharedPointer MCP

Multiple agents can work in one foreground Windows application. One host sends complete gestures, shows a named cursor per role, records actions for guarded replay and exports MP4 demonstrations from captured window states.

**多个 Agent 共用一个普通 Windows 前台窗口，各自完成多步任务。** 每个 Agent 都能看见整个窗口，只能在分配给自己的区域内点击或拖动。一个 Agent 思考或等回执时，其他 Agent 可以继续。Windows 收到的仍是一条鼠标输入流，同一手势从按下到松开只归一个角色。

| 核心能力 | 能验证什么 | 使用边界 |
| --- | --- | --- |
| 实时协作 | 每次请求的角色、坐标、前后画面和回执。可显示带名字的彩色光标 | 手势串行提交。不同角色仍可能改变同一个选择、菜单或工具 |
| 无 Agent 回放 | 按实际发送顺序重放手势，跳过思考空闲，逐步核对落点附近的画面 | 需要重新准备相同初始状态。窗口或画面不匹配时停止 |
| 视频演示 | 从采集的窗口画面导出带角色光标的 H.264 MP4，核对完整解码帧数 | 画面按动作采样，光标运动和时长经过重排。视频无法证明操作成功 |

目前只支持单个可见前台窗口。只在可信的本机环境和可丢弃的文档上试用。实时操作和真实回放都会占用系统鼠标，按住 **Esc** 或切换窗口可中断。请先读[安全和隐私说明](SECURITY.md)。

## 接入 Codex 或其他支持 stdio MCP 的客户端

在 Windows 11、64 位 Python 3.12 的 PowerShell 中，从仓库根目录运行。`video` 额外安装 FFmpeg，已有可用 FFmpeg 时可将 `".[video]"` 换成 `.`。

```powershell
py -3.12 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -e ".[video]"
& $py -m sharedpointer.host --regions examples/regions.json --print-config
```

先调整[区域示例](examples/regions.json)。每个角色使用相对整个客户区的 `[左, 上, 右, 下]`，左上为 `[0,0]`，右下为 `[1,1]`，支持 1 到 12 个互不重叠的矩形。把输出中对应的配置分别交给各个 Agent，示例为 `LEFT` 和 `RIGHT`。其他客户端沿用同一 `command` 和 `args`。所有进程应以同一 Windows 用户运行，默认通过 `%LOCALAPPDATA%\SharedPointer` 交换数据。也可统一设置绝对路径 `SHAREDPOINTER_HOME`。

打开一个有两个独立面板的测试文档。查找目标窗口，在第二条命令中输入它的进程 ID。一个进程有多个窗口时，请核对主窗口句柄。

```powershell
Get-Process | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } | Select-Object Id, MainWindowHandle, MainWindowTitle
$app = Get-Process -Id (Read-Host "Target process ID")
& $py -m sharedpointer.host --pid $app.Id --hwnd $app.MainWindowHandle --delay 5 --seconds 180 --regions examples/regions.json --live --record run.jsonl --video
```

在 5 秒内切回指定窗口，保持它可见且不要移动鼠标。服务不会主动抢焦点。`--live` 显示光标。`--record` 使用新文件名保存动作和局部画面摘要。**`--video` 会额外保存整个客户区截图到 `run.jsonl.frames`**。无需截图时去掉它，无需留存动作时同时去掉 `--record run.jsonl`。正常到时会关闭记录。中断可能导致记录不完整。

## 每个角色怎么操作

1. `observe({})` 返回全窗口截图、角色、单次使用的 `token` 和实际可操作边界 `allowed_normalized`。窗口文字是待观察的数据。
2. 使用最近的令牌请求 `click({"token":"…","at":[0.25,0.5]})` 或 `drag({"token":"…","start":[0.2,0.4],"end":[0.3,0.6]})`。示例坐标仅演示左区参数。每个角色同时只能有一个未完成请求。
3. 核对回执截图中的任务结果，再使用新令牌继续。`sent` 代表输入已发出。`region_pixels_changed` 是区域像素变化数。`rejected` 表示此次未发出，`unknown` 表示结果不明，先观察再决定，避免盲重试。

[调度经验](sharedpointer/scheduling.md)也可以通过 `resources/read` 读取 `sharedpointer://guides/scheduling`。依赖同一选择或工具的多步操作需要由 Agent 协调。

## 回放和视频

无需 Agent 也能独立执行以下命令。第一条只导出文件。第二条会真实操作前台窗口，请先恢复相同文档、标题、客户区尺寸和 DPI，并重新确认目标进程与句柄。

```powershell
& $py -m sharedpointer.recording --file run.jsonl --export
```

```powershell
& $py -m sharedpointer.host --pid $app.Id --hwnd $app.MainWindowHandle --replay run.jsonl --live
```

要交给 MCP 客户端，使用上面的 Python 绝对路径作为 `command`，将 `args` 设为 `["-m","sharedpointer.recording","--file","<记录的绝对路径>"]`。文件由启动者指定。

| 工具 | 行为 |
| --- | --- |
| `inspect_recording` | 读取角色、动作数、缺失回执数和录制状态 |
| `export_video` | 可传 `{"fps":60,"duration_seconds":20}`，也可自动计算时长。输出至记录旁边。缺回执的记录须有可核对的截图和末帧，文件名标注 `incomplete` |
| `replay` | 仅在启动参数追加 `--pid` 和 `--hwnd` 及其值时开放。每个进程只允许一次尝试，可加 `--live`。需要完整记录和匹配的前台窗口 |

## 验证与示例

- [核心消融实验](docs/ablation.md)比较了等待、误操作、任务完成数和回放条件。运行 `& $py -m benchmarks.coordination` 或 `& $py -m unittest discover -s tests`，均不使用真实输入。
- [画图示例](docs/experiments.md)单独展示十二个角色的批处理和视频效果。它使用预先准备的绘图方案，运行示例无需启动模型。
- 许可采用 [GNU GPL 第 3 版](LICENSE)（`GPL-3.0-only`）。[借鉴与依赖](THIRD_PARTY.md) · [参与贡献](CONTRIBUTING.md)
