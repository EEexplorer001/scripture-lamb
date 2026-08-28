#!/usr/bin/env python3
# 模拟身体:免提续听(VAD 自动断句,不用按键)+ 半双工 + 起始本地反射;并发接收下行。
# 麦克风/播放/VAD 都走 scripturelamb.body(将来 Pi 身体复用同一套,只换音频后端)。
import asyncio, base64, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根入 path

import websockets
from scripturelamb.body import audio
from scripturelamb.body.listen import HalfDuplex, listen_loop

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8799"
MAX = 32 * 1024 * 1024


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
    elif t == "heard":
        print(f"你(语音):{o['text']}")             # 识别到的语音文字
    elif t == "state" and o.get("phase") == "listening":
        pass                                          # 起始本地反射已在 on_start 打印
    elif t == "error":
        print(f"⚠️ 出错:{o['message']}")


async def main():
    async with websockets.connect(URL, max_size=MAX) as ws:
        await ws.send(json.dumps({"type": "hello", "caps": ["screen", "speaker", "mic"]}))
        hd = HalfDuplex()
        send_lock = asyncio.Lock()

        async def send(o):
            async with send_lock:
                await ws.send(json.dumps(o))

        async def receiver():
            try:
                async for raw in ws:
                    o = json.loads(raw)
                    _show(o)
                    if o.get("type") == "say" and o.get("audio"):
                        hd.mute()                     # 半双工:说话时静音麦克风,防自听
                        try:
                            await audio.play(base64.b64decode(o["audio"]))
                        finally:
                            hd.unmute()
            except (websockets.ConnectionClosed, asyncio.CancelledError):
                pass

        async def listener():
            if not audio.available():
                print("(sox 不可用 → 免提关闭,请打字。装 sox 后可语音。)")
                return

            async def send_listening():
                await send({"type": "listening"})

            async def send_audio(wav):
                await send({"type": "audio", "format": "wav", "rate": audio.RATE,
                            "data": base64.b64encode(wav).decode("ascii")})

            await listen_loop(record=audio.record_utterance,
                              send_listening=send_listening, send_audio=send_audio,
                              halfduplex=hd, on_start=lambda: print("\n👂 在听…", flush=True))

        recv_task = asyncio.create_task(receiver())
        listen_task = asyncio.create_task(listener())
        print("已连大脑。直接说话即可(免提,自动断句);也能打字。:q 退出。")
        loop = asyncio.get_event_loop()
        try:
            while True:
                q = await loop.run_in_executor(None, input, "\n你(说话或打字):")
                if q.strip() in (":q", "quit", "exit"):
                    break
                if q.strip():
                    await send({"type": "user_text", "text": q.strip()})
        finally:
            recv_task.cancel()
            listen_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
