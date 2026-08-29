#!/usr/bin/env python3
# 一键启动:大脑 + 身体/脸 两个进程一起拉起(它们仍是脑身分离的独立进程,只是同机同命令启动)。
#   ./.venv/bin/python run.py
# 然后浏览器打开 http://127.0.0.1:8800。Ctrl+C 一起关。
# 真机器人上大脑/身体在两台机器,各自单独启动(见 README);本脚本只为桌面单机方便。
import os, signal, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
env = os.environ.copy()
env.setdefault("CHAT_MODEL", "qwen2.5:7b")

# 允许 run.py 后面追加大脑 URL(默认本机)。
brain_url = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8799"

procs = []


def _spawn(label, args):
    print(f"▶ 启动{label}…", flush=True)
    return subprocess.Popen([PY, *args], cwd=HERE, env=env)


def main():
    try:
        procs.append(_spawn("大脑(brain)", ["-m", "scripturelamb.brain.server"]))
        time.sleep(1.0)                                   # 让大脑先绑定端口
        procs.append(_spawn("身体+脸(body)", [os.path.join(HERE, "tools", "body_server.py"), brain_url]))
        print("\n✅ 就绪 → 浏览器打开 http://127.0.0.1:8800   (Ctrl+C 一起关闭)\n", flush=True)
        # 任一子进程退出就整体收摊
        while all(p.poll() is None for p in procs):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()
        print("已全部关闭。", flush=True)


if __name__ == "__main__":
    main()
