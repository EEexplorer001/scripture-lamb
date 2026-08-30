#!/usr/bin/env bash
# 读经小羊 · 启动器。双击即用:确保 Ollama 在跑 → 起大脑+身体 → 自动打开浏览器看脸。
# 关闭此终端窗口或按 Ctrl+C 即整体停止。首次请先双击 setup.command 完成安装。
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"
PY="$HERE/.venv/bin/python"

[ -x "$PY" ] || { echo "还没装好。请先双击 setup.command 完成安装。"; exit 1; }

ollama_up(){ curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; }
if ! ollama_up; then
  echo "启动 Ollama 服务…"
  command -v ollama >/dev/null || { echo "找不到 ollama 命令,请先跑 setup.command。"; exit 1; }
  ("$(command -v ollama)" serve >/dev/null 2>&1 &)
  for _ in $(seq 1 30); do ollama_up && break; sleep 1; done
  ollama_up || { echo "Ollama 服务起不来,手动运行 ollama serve 后重试。"; exit 1; }
fi

# 后台等界面端口就绪后自动开浏览器(不阻塞主进程)
( for _ in $(seq 1 40); do
    curl -sf http://127.0.0.1:8800 >/dev/null 2>&1 && { open "http://127.0.0.1:8800"; break; }
    sleep 0.5
  done ) &

echo "▶ 启动读经小羊…(浏览器将自动打开 http://127.0.0.1:8800;Ctrl+C 或关窗停止)"
exec "$PY" run.py
