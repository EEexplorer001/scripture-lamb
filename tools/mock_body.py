#!/usr/bin/env python3
# 模拟身体:后台协程持续接收并显示(被动回答 + 随时推来的主动消息),前台读键盘输入。
import asyncio, base64, json, subprocess, sys, tempfile
import websockets

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8799"


def _play(audio_b64):
    # 收到语音就用 afplay 非阻塞播放(macOS 自带)
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(base64.b64decode(audio_b64))
            path = f.name
        subprocess.Popen(["afplay", path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _show(o):
    t = o.get("type")
    proactive = o.get("origin") == "proactive"
    if t == "action":
        who = "🐑主动 " if proactive else ""
        print(f"\n  [{who}表情 {o['emotion']} / 动作 {o['gesture']} / "
              f"强度 {o['intensity']} / 时长 {o['duration']}s]")
    elif t == "say":
        who = "🐑(主动)" if proactive else "🧠"
        print(f"{who} {o['text']}")
        if o.get("refs"):
            print("   参考:", ", ".join(o["refs"]))
        if o.get("audio"):
            _play(o["audio"])          # 有语音就出声
        print("你:", end="", flush=True)
    elif t == "error":
        print(f"⚠️ 出错:{o['message']}")


async def main():
    async with websockets.connect(URL) as ws:
        await ws.send(json.dumps({"type": "hello", "caps": ["screen", "speaker"]}))
        print("已连大脑(它可能会在你静默时主动开口)。输入问题(:q 退出)")

        async def receiver():
            try:
                async for raw in ws:
                    _show(json.loads(raw))
            except (websockets.ConnectionClosed, asyncio.CancelledError):
                pass
        recv_task = asyncio.create_task(receiver())
        loop = asyncio.get_event_loop()
        try:
            while True:
                q = await loop.run_in_executor(None, input, "\n你:")
                if q.strip() in (":q", "quit", "exit"):
                    break
                await ws.send(json.dumps({"type": "user_text", "text": q}))
        finally:
            recv_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
