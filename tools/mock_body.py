#!/usr/bin/env python3
# 模拟身体:后台协程持续接收并显示(被动回答 + 随时推来的主动消息),前台读键盘输入。
import asyncio, base64, json, os, subprocess, sys, tempfile
import websockets

REC_SECONDS = int(os.environ.get("REC_SECONDS", "5"))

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
    elif t == "heard":
        print(f"你(语音):{o['text']}")       # 识别到的语音文字,立刻回显
    elif t == "error":
        print(f"⚠️ 出错:{o['message']}")


async def main():
    async with websockets.connect(URL, max_size=32 * 1024 * 1024) as ws:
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
                q = await loop.run_in_executor(None, input, "\n你(直接打字,或 /v 语音说话):")
                if q.strip() in (":q", "quit", "exit"):
                    break
                if q.strip() == "/v":
                    await _record_and_send(ws)
                    continue
                await ws.send(json.dumps({"type": "user_text", "text": q}))
        finally:
            recv_task.cancel()


async def _record_and_send(ws):
    # 用 sox 从麦克风录一段(固定时长),作为 audio 消息上传(首次会弹麦克风授权)
    print(f"🎤 录音 {REC_SECONDS} 秒,请说话…", flush=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        proc = await asyncio.create_subprocess_exec(
            "sox", "-d", "-r", "16000", "-c", "1", "-b", "16", path, "trim", "0", str(REC_SECONDS),
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        await proc.wait()
        with open(path, "rb") as fp:
            data = base64.b64encode(fp.read()).decode("ascii")
        await ws.send(json.dumps({"type": "audio", "format": "wav", "data": data}))
        print("已发送,识别中…")
    finally:
        if os.path.exists(path):
            os.remove(path)


if __name__ == "__main__":
    asyncio.run(main())
