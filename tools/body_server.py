#!/usr/bin/env python3
# 身体枢纽:连大脑(复用全部 Python 身体:采麦/播音/半双工/降级/声音/failover)+ 给浏览器脸供数据。
# 浏览器只做显示/输入(架构里的"屏幕脸" B1)。音频硬件仍在 Python 侧。
#   终端A:python -m scripturelamb.brain.server
#   终端B:python tools/body_server.py     → 浏览器打开 http://127.0.0.1:8800
import asyncio, base64, functools, json, os, random, sys, threading, time
import http.server

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import websockets
from scripturelamb.body import audio, sound
from scripturelamb.body.listen import HalfDuplex, listen_loop
from scripturelamb.body.reflex_brain import LocalReflexBrain
from scripturelamb.body.brain_client import Failover, LocalBrainAdapter
from scripturelamb.scripture import load_bible
from scripturelamb.brain import stt, tts

BRAIN_URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8799"
HTTP_PORT = int(os.environ.get("BODY_HTTP_PORT", "8800"))
WS_PORT = int(os.environ.get("BODY_WS_PORT", "8801"))
MAX = 32 * 1024 * 1024
RETRY_S = 3.0
IDLE_SOUND = os.environ.get("IDLE_SOUND", "0").lower() in ("1", "true", "on", "yes")
WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")


def _serve_static():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=WEB_DIR)
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", HTTP_PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def _local_say(text):
    try:
        return tts._say(text)
    except Exception:
        return None


async def main():
    verses = load_bible()
    reflex = LocalReflexBrain(verses)
    hd = HalfDuplex()
    st = {"ws": None, "running": True, "mic_on": True, "audio_on": True,
          "brain_busy": False, "busy_since": 0.0}
    browsers = set()
    BUSY_WATCHDOG_S = 25.0                              # brain_busy 卡死超时自动解闸(防永久失聪)

    def set_busy(v):
        st["brain_busy"] = v
        if v:
            st["busy_since"] = time.monotonic()

    async def to_browser(obj):
        if not browsers:
            return
        data = json.dumps(obj, ensure_ascii=False)
        for b in list(browsers):
            try:
                await b.send(data)
            except Exception:
                browsers.discard(b)

    failover = Failover(on_switch=lambda up: asyncio.ensure_future(
        to_browser({"type": "body", "event": "link", "online": up})))

    async def play_muted(audio_bytes):
        if not st["audio_on"]:                 # 音频输出关:静默(不放、不阻塞、不动嘴)
            return
        hd.mute()
        await to_browser({"type": "body", "event": "speaking", "on": True})
        try:
            await audio.play(audio_bytes, abort=lambda: not st["audio_on"])   # 关音频即掐断(#2)
        finally:
            hd.unmute()
            await to_browser({"type": "body", "event": "speaking", "on": False})

    def emit(role, text, refs):            # 降级本地脑的输出 → 浏览器显示
        if role == "heard":
            asyncio.ensure_future(to_browser({"type": "heard", "text": text}))
        elif role == "local":
            asyncio.ensure_future(to_browser(
                {"type": "say", "text": text, "refs": refs, "origin": "local"}))

    adapter = LocalBrainAdapter(
        reflex, transcribe=(stt.transcribe if stt.available() else None),
        synthesize=(_local_say if tts._say_available() else None), play=play_muted, emit=emit)

    async def on_text(text):
        set_busy(True)                        # 一发输入即闸麦,别在思考/说话时再听
        ws = st["ws"]
        if ws and failover.online:
            await ws.send(json.dumps({"type": "user_text", "text": text}))
        else:
            await adapter.on_text(text)
            set_busy(False)                   # 降级本地是同步的,答完即解

    async def on_audio(wav):
        set_busy(True)
        await to_browser({"type": "body", "event": "listening", "on": False})   # 成句即退出倾听
        ws = st["ws"]
        if ws and failover.online:
            await ws.send(json.dumps({"type": "audio", "format": "wav", "rate": audio.RATE,
                                      "data": base64.b64encode(wav).decode("ascii")}))
        else:
            await adapter.on_audio(wav)
            set_busy(False)

    async def on_listening():
        await to_browser({"type": "body", "event": "listening", "on": True})
        ws = st["ws"]
        if ws and failover.online:
            await ws.send(json.dumps({"type": "listening"}))

    async def clear_listening():                       # 起始发过 listening 却没成句 → 清,别卡住
        await to_browser({"type": "body", "event": "listening", "on": False})

    async def connector():
        while st["running"]:
            try:
                async with websockets.connect(BRAIN_URL, max_size=MAX) as ws:
                    await ws.send(json.dumps({"type": "hello", "caps": ["screen", "speaker", "mic"]}))
                    st["ws"] = ws
                    failover.mark_up()
                    async for raw in ws:
                        o = json.loads(raw)
                        typ = o.get("type")
                        if typ == "state":             # 大脑思考/说话期闸麦(#7),idle 解闸
                            ph = o.get("phase")
                            if ph == "thinking":
                                set_busy(True)
                            elif ph == "idle":
                                set_busy(False)
                        # 转浏览器显示:say/say_done 去掉 audio(浏览器不放音,Python 放;避免大帧超 WS 上限)
                        disp = {k: v for k, v in o.items() if k != "audio"} if typ in ("say", "say_done") else o
                        await to_browser(disp)
                        if typ == "action" and o.get("origin") == "proactive":
                            await to_browser({"type": "body", "event": "sound",
                                              "emotion": o.get("emotion", "curious")})
                            await play_muted(sound.synth(o.get("emotion", "curious")))
                        if typ == "sound":                         # 语音指令触发的小声音
                            await play_muted(sound.synth(o.get("name", "calm")))
                        if typ in ("say", "say_done") and o.get("audio"):
                            await play_muted(base64.b64decode(o["audio"]))
            except (OSError, websockets.ConnectionClosed, websockets.InvalidHandshake,
                    ConnectionError, asyncio.CancelledError):
                pass
            st["ws"] = None
            set_busy(False)                   # 断线解闸,降级模式麦克风能用
            failover.mark_down()
            if not st["running"]:
                break
            await asyncio.sleep(RETRY_S)

    async def record(on_start=None):
        # mic 关 / 大脑思考说话中 / 半双工静音 → 都不采集(状态半双工:思考期不听,消除排队乱序)
        if st["brain_busy"] and time.monotonic() - st["busy_since"] > BUSY_WATCHDOG_S:
            set_busy(False)                   # ★看门狗:brain_busy 卡死超时自动解闸(永不再永久失聪)
        if not st["mic_on"] or st["brain_busy"]:
            await asyncio.sleep(0.15)
            return None
        return await audio.record_utterance(
            on_start=on_start,
            abort=lambda: hd.muted or not st["mic_on"] or st["brain_busy"])

    async def listener():
        if not audio.available():
            return
        await listen_loop(record=record, send_listening=on_listening, send_audio=on_audio,
                          halfduplex=hd, on_start=lambda: None, on_discard=clear_listening)

    async def idle_noise():
        if not IDLE_SOUND:
            return
        while st["running"]:
            await asyncio.sleep(random.uniform(45, 90))
            if not hd.muted:
                await to_browser({"type": "body", "event": "sound", "emotion": "idle"})
                await play_muted(sound.synth("idle"))

    async def browser_handler(ws):
        browsers.add(ws)
        # 连上即告知当前开关状态,让页面按钮反映真实值
        await ws.send(json.dumps({"type": "body", "event": "config",
                                  "mic": st["mic_on"], "audio": st["audio_on"]}))
        try:
            async for raw in ws:
                msg = json.loads(raw)
                t = msg.get("type")
                if t == "user_text" and msg.get("text"):
                    await on_text(msg["text"])
                elif t == "control" and msg.get("key") in ("mic", "audio"):
                    st[msg["key"] + "_on"] = bool(msg.get("on"))   # 身体控制,不涉大脑
                    if msg["key"] == "mic" and not msg.get("on"):  # 关麦即清 listening,别卡死
                        await to_browser({"type": "body", "event": "listening", "on": False})
                elif t == "config" and st["ws"]:                   # 活跃度/主动说话/世界/语音指令 → 转大脑
                    await st["ws"].send(json.dumps(msg))
        except websockets.ConnectionClosed:
            pass
        finally:
            browsers.discard(ws)

    _serve_static()
    print(f"🐑 小羊界面就绪 → 浏览器打开 http://127.0.0.1:{HTTP_PORT}", flush=True)
    tasks = [asyncio.create_task(t) for t in (connector(), listener(), idle_noise())]
    try:
        async with websockets.serve(browser_handler, "127.0.0.1", WS_PORT, max_size=MAX):
            await asyncio.Future()
    finally:
        st["running"] = False
        for t in tasks:
            t.cancel()


if __name__ == "__main__":
    asyncio.run(main())
