#!/usr/bin/env python3
# 模拟身体:免提续听(P3)+ 主脑失联自动降级本地脑(P4)。
# 连着主脑 → 全功能(7B/记忆/世界感知,走 WebSocket);连不上 → 本地陪伴(经文直查/模板/兜底 + 本地 say)。
import asyncio, base64, json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根入 path

import websockets
from scripturelamb.body import audio, sound
from scripturelamb.body.listen import HalfDuplex, listen_loop
from scripturelamb.body.reflex_brain import LocalReflexBrain
from scripturelamb.body.brain_client import Failover, LocalBrainAdapter
from scripturelamb.scripture import load_bible
from scripturelamb.brain import stt, tts

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8799"
MAX = 32 * 1024 * 1024
RETRY_S = 3.0
# idle 偶发小 noise(小羊自己的嗓音活气)。默认关(非人人受得了,同主动说话旋钮);开=IDLE_SOUND=1。
IDLE_SOUND = os.environ.get("IDLE_SOUND", "0").lower() in ("1", "true", "on", "yes")


def _show(o):
    t = o.get("type")
    proactive = o.get("origin") == "proactive"
    if t == "action":
        who = "🐑主动 " if proactive else ""
        print(f"\n  [{who}表情 {o['emotion']} / 动作 {o['gesture']} / "
              f"强度 {o['intensity']} / 时长 {o['duration']}s]")
    elif t == "say":                                   # 主动/问候(整段)
        who = "🐑(主动)" if proactive else "🧠"
        print(f"{who} {o['text']}")
        if o.get("refs"):
            print("   参考:", ", ".join(o["refs"]))
    elif t == "say_delta":                             # 流式:逐段续打(不换行)
        print(o["text"], end="", flush=True)
    elif t == "say_done":                              # 流式收尾:换行 + 经文
        print()
        if o.get("refs"):
            print("   参考:", ", ".join(o["refs"]))
    elif t == "heard":
        print(f"你(语音):{o['text']}")
    elif t == "state" and o.get("phase") == "thinking":
        print("🧠 ", end="", flush=True)               # 流式前缀,后续 say_delta 续打
    elif t == "error":
        print(f"⚠️ 出错:{o['message']}")


def _local_say(text):
    # 降级出声:直接走本机 say(离线可用,不碰 edge 的网络)
    try:
        return tts._say(text)
    except Exception:
        return None


async def main():
    verses = load_bible()
    reflex = LocalReflexBrain(verses)
    hd = HalfDuplex()
    failover = Failover(on_switch=lambda up: print(
        "\n🔗 主脑已恢复,全功能回来了。" if up
        else "\n🔌 连不上主脑,进入本地陪伴模式(念经文 / 问候 / 优雅兜底)。"))
    st = {"ws": None, "running": True}

    async def play_muted(audio_bytes):
        hd.mute()                                   # 半双工:说话时静音麦克风
        try:
            await audio.play(audio_bytes)
        finally:
            hd.unmute()

    def emit(role, text, refs):
        if role == "heard":
            print(f"你(语音):{text}")
        elif role == "local":
            print(f"🐑(本地陪伴) {text}")
            if refs:
                print("   参考:", ", ".join(refs))

    adapter = LocalBrainAdapter(
        reflex,
        transcribe=(stt.transcribe if stt.available() else None),
        synthesize=(_local_say if tts._say_available() else None),
        play=play_muted, emit=emit)

    async def on_text(text):
        ws = st["ws"]
        if ws and failover.online:
            await ws.send(json.dumps({"type": "user_text", "text": text}))
        else:
            await adapter.on_text(text)

    async def on_audio(wav):
        ws = st["ws"]
        if ws and failover.online:
            await ws.send(json.dumps({"type": "audio", "format": "wav", "rate": audio.RATE,
                                      "data": base64.b64encode(wav).decode("ascii")}))
        else:
            await adapter.on_audio(wav)

    async def on_listening():
        ws = st["ws"]
        if ws and failover.online:
            await ws.send(json.dumps({"type": "listening"}))
        # 本地模式:倾听反射已由 on_start 本地打印,不用发信号

    async def connector():
        # 维护与主脑的连接:连上则收下行并播音;断开则降级并退避重连。
        while st["running"]:
            try:
                async with websockets.connect(URL, max_size=MAX) as ws:
                    await ws.send(json.dumps({"type": "hello", "caps": ["screen", "speaker", "mic"]}))
                    st["ws"] = ws
                    failover.mark_up()
                    async for raw in ws:
                        o = json.loads(raw)
                        _show(o)
                        # 主动动作 → 出一声它自己的小声音(回复不 blip,升调说话已是它的声,避免机械)
                        if o.get("type") == "action" and o.get("origin") == "proactive":
                            await play_muted(sound.synth(o.get("emotion", "curious")))
                        if o.get("type") == "sound":               # 语音指令触发的小声音
                            await play_muted(sound.synth(o.get("name", "calm")))
                        if o.get("type") in ("say", "say_done") and o.get("audio"):
                            await play_muted(base64.b64decode(o["audio"]))
            except (OSError, websockets.ConnectionClosed, websockets.InvalidHandshake,
                    ConnectionError, asyncio.CancelledError):
                pass
            st["ws"] = None
            failover.mark_down()
            if not st["running"]:
                break
            await asyncio.sleep(RETRY_S)             # 退避后重连

    async def record(on_start=None):
        # 采集时带 abort:一旦半双工静音(机器人在说/在响)→ 立即停采,防自听
        return await audio.record_utterance(on_start=on_start, abort=lambda: hd.muted)

    async def listener():
        if not audio.available():
            print("(sox 不可用 → 免提关闭,请打字。)")
            return
        await listen_loop(record=record, send_listening=on_listening, send_audio=on_audio,
                          halfduplex=hd, on_start=lambda: print("\n👂 在听…", flush=True))

    async def idle_noise():
        # idle 偶发它自己的小 noise(活气)。半双工内播,不自扰。IDLE_SOUND 关则不跑。
        if not IDLE_SOUND:
            return
        while st["running"]:
            await asyncio.sleep(random.uniform(45, 90))
            if not hd.muted:
                await play_muted(sound.synth("idle"))

    conn_task = asyncio.create_task(connector())
    listen_task = asyncio.create_task(listener())
    idle_task = asyncio.create_task(idle_noise())
    print("已启动。直接说话(免提)或打字;连不上主脑会自动本地陪伴。:q 退出。")
    loop = asyncio.get_event_loop()
    try:
        while True:
            q = await loop.run_in_executor(None, input, "\n你(说话或打字):")
            if q.strip() in (":q", "quit", "exit"):
                break
            if q.strip():
                await on_text(q.strip())
    finally:
        st["running"] = False
        conn_task.cancel()
        listen_task.cancel()
        idle_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
