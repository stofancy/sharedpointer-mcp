@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python.exe"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
set "PYTHONUTF8=1"
echo 将在新的 Windows 画图文档内真实绘制，12 个彩色光标会显示各自分工。
echo 请等桌面空闲，绘制期间请勿移动鼠标。按住 Esc 或切换窗口可停止。
set "MODE="
if /i "%~1"=="--short" set "MODE=--short"
"%PY%" -m sharedpointer.paint.atlas.live_plate %MODE%
if errorlevel 1 goto fail
exit /b 0
:fail
echo 已停止，之前的文档会保留。请查看上方的报错和任务名称。
pause
exit /b 1
