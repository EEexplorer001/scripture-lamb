# WebSocket 服务:被动(用户)路径 + 主动(自发)后台循环,由 SessionState 仲裁。
# 保证:主动绝不覆盖/阻塞被动——被动置 busy、主动只在 not busy 时发;发送走同一把锁避免交错。
import asyncio, contextlib, json, os, random, threading, time
import websockets
from . import protocol, orchestrator, proactive, initiative, vocabulary, world, commands
from .context import Context
from .. import client

_MAX_MSG = 32 * 1024 * 1024   # 放宽消息上限:语音(base64 wav)可能超默认 1MB
IDLE_THRESHOLD_S = float(os.environ.get("PROACTIVE_THRESHOLD_S", "180"))
IDLE_COOLDOWN_S = float(os.environ.get("PROACTIVE_COOLDOWN_S", "180"))
# 活跃度 0~1(越高越爱主动、越少发呆);主动说话开关(关=只主动做动作,绝不主动说话)。
ACTIVITY = float(os.environ.get("PROACTIVE_ACTIVITY", "0.3"))
ALLOW_SPEECH = os.environ.get("PROACTIVE_SPEECH", "1").lower() in ("1", "true", "on", "yes")
# 单段话上限 / 倾听看门狗:只有 listening 起始却迟迟没等到 audio,过此秒数即解除抑制,主动不被永久卡死。
LISTEN_MAX_S = float(os.environ.get("LISTEN_MAX_S", "15"))


def _make_handler(E, verses, memory, idle_threshold, idle_cooldown, activity, allow_speech):
    async def handler(ws):
        ctx = Context(memory=memory, allow_speech=allow_speech)   # 会话(短期)+ 主动说话开关
        state = proactive.SessionState(last_activity=time.monotonic(),
                                       last_proactive=time.monotonic())
        send_lock = asyncio.Lock()                   # 输出通道互斥,主动/被动不交错
        cfg = {"activity": activity, "allow_speech": allow_speech}   # 运行时可改(config 上行热更新)

        async def send_msgs(msgs):
            async with send_lock:
                for o in msgs:
                    await ws.send(json.dumps(o, ensure_ascii=False))

        async def _stream_and_send(msg):
            # 流式:阻塞生成器在线程跑,call_soon_threadsafe 推 asyncio.Queue,主循环读并逐条下发。
            q = asyncio.Queue()
            loop = asyncio.get_running_loop()
            # 搜索时把"正在搜索xx"事件线程安全地插进流(#9,像 ChatGPT 显示搜索过程)
            world.set_search_notifier(
                lambda query: loop.call_soon_threadsafe(q.put_nowait, protocol.search(query)))

            def worker():
                try:
                    for m in orchestrator.iter_inbound(msg, E, verses, ctx):
                        loop.call_soon_threadsafe(q.put_nowait, m)
                except Exception as e:
                    loop.call_soon_threadsafe(q.put_nowait, protocol.error(str(e)))
                    loop.call_soon_threadsafe(q.put_nowait, protocol.state("idle"))
                loop.call_soon_threadsafe(q.put_nowait, None)   # 结束哨兵
            threading.Thread(target=worker, daemon=True).start()
            try:
                while True:
                    m = await q.get()
                    if m is None:
                        break
                    await send_msgs([m])
            finally:
                world.set_search_notifier(None)

        # ---- 主动(自发)后台循环 ----
        async def gen(behavior):
            mems = memory.recent() if memory else []
            return await asyncio.to_thread(initiative.proactive, behavior, mems,
                                           orchestrator._world_ctx())

        async def send_proactive(behavior, tier, text):
            if tier == "gesture":                    # 只做动作、不出声(与声音解耦)
                emo, ges = proactive.gesture_semantic(behavior)
                _, i, d = vocabulary.style(emo)
                await send_msgs([protocol.action(emo, ges, i, d, origin="proactive")])
            elif tier == "sound":                    # 只出声、不做动作(独立档,身体合成一声小 noise)
                await send_msgs([protocol.sound(proactive.sound_semantic(behavior), origin="proactive")])
            else:                                    # 说话 + 动作(合成语音才有声)
                audio = await asyncio.to_thread(orchestrator.tts_audio, text)
                g, i, d = vocabulary.style("warm")
                await send_msgs([protocol.action("warm", g, i, d, origin="proactive"),
                                 protocol.say(text, audio, [], origin="proactive")])

        async def idle_loop():
            # 小步轮询(每~1s),每步按**当前**活跃度重算间隔,由 tick 的 cooldown 自然节流。
            # 关键:活跃度中途一改,~1s 内即按新值生效 → 均匀发放,不再"先死一大段再狂暴"
            # (旧 bug:整段睡按旧活跃度算,睡在 100 多秒里不重读,拖满也得干等睡醒才爆)。
            avoid = None
            while True:
                await asyncio.sleep(random.uniform(0.6, 1.2))
                act = cfg["activity"]
                eff_threshold = proactive.scale_interval(idle_threshold, act)          # 满档≈2s
                eff_cooldown = proactive.scale_interval(idle_cooldown, act, floor=1.0)  # 满档≈1s
                try:
                    r = await proactive.tick(
                        state, gen=gen, send=send_proactive, clock=time.monotonic,
                        rng=random, threshold=eff_threshold, cooldown=eff_cooldown,
                        activity=act, allow_speech=cfg["allow_speech"], avoid=avoid)
                    if r and r != "quiet":
                        avoid = r
                except Exception:
                    pass                             # 主动出错绝不影响被动

        idle_task = asyncio.create_task(idle_loop())

        # ---- 被动(用户)路径:最高优先级 ----
        try:
            async for raw in ws:
                try:
                    msg = protocol.parse_inbound(raw)
                except Exception as e:
                    await send_msgs([protocol.error(str(e)), protocol.state("idle")])
                    continue
                if msg.get("type") == "config":      # 运行时热更新:活跃度/主动说话/世界模式,不重启
                    if "activity" in msg:
                        cfg["activity"] = float(msg["activity"])
                    if "allow_speech" in msg:
                        cfg["allow_speech"] = bool(msg["allow_speech"])
                        ctx.allow_speech = cfg["allow_speech"]
                    if "world_sense" in msg:
                        world.set_runtime(bool(msg["world_sense"]))
                    if "voice_commands" in msg:
                        commands.set_enabled(bool(msg["voice_commands"]))
                    if "temperature" in msg:
                        client.set_runtime(temperature=msg["temperature"])
                    if "max_len" in msg:
                        client.set_runtime(num_predict=msg["max_len"])
                    continue
                if msg.get("type") == "listening":   # 控制信号:粘性抑制主动 + 广播,不进 orchestrator
                    now = time.monotonic()
                    state.listening = True           # 跨 listening→audio 两条消息持续,别插用户话
                    state.listen_deadline = now + LISTEN_MAX_S
                    state.last_activity = now
                    await send_msgs([protocol.state("listening")])
                    continue
                state.busy = True                    # 抢占:一置 busy,主动就发不出去了
                try:
                    if msg.get("type") in ("user_text", "audio"):
                        await _stream_and_send(msg)  # 流式:逐段增量下发(感知延迟↓)
                    else:
                        await send_msgs(await asyncio.to_thread(
                            orchestrator.handle_inbound, msg, E, verses, ctx))
                except Exception as e:
                    await send_msgs([protocol.error(str(e)), protocol.state("idle")])
                state.last_activity = time.monotonic()
                if msg.get("type") == "audio":       # 整段话已消费 → 退出倾听
                    state.listening = False
                state.busy = False
        finally:
            idle_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await idle_task
    return handler


@contextlib.asynccontextmanager
async def serve(E, verses, host="0.0.0.0", port=8799, memory=None,
                idle_threshold=None, idle_cooldown=None, activity=None, allow_speech=None):
    handler = _make_handler(
        E, verses, memory,
        IDLE_THRESHOLD_S if idle_threshold is None else idle_threshold,
        IDLE_COOLDOWN_S if idle_cooldown is None else idle_cooldown,
        ACTIVITY if activity is None else activity,
        ALLOW_SPEECH if allow_speech is None else allow_speech)
    async with websockets.serve(handler, host, port, max_size=_MAX_MSG) as srv:
        yield srv


def _warmup():
    from scripturelamb import client
    print("预热模型中(首次加载,请稍候)…", flush=True)
    try:
        client.embed(["预热"])
        client.chat([{"role": "user", "content": "你好"}])
    except Exception as e:
        print(f"[预热跳过] {e}", flush=True)


def main():
    from scripturelamb import index
    from .memory import MemoryStore
    E, verses = index.load_index()
    mem_path = os.environ.get("MEMORY_PATH", os.path.join(index.BASE, "data", "memory"))
    memory = MemoryStore(mem_path)
    _warmup()
    print(f"🧠 大脑 app 就绪,监听 ws://0.0.0.0:8799(长期记忆:{len(memory.facts)} 条)")
    print(f"   ⚙️ 主动说话: {'开' if ALLOW_SPEECH else '关(只做动作)'} | "
          f"活跃度: {ACTIVITY} | 静默阈值: {IDLE_THRESHOLD_S}s | "
          f"天气: {'开' if os.environ.get('WORLD_SENSE', '0').lower() in ('1', 'true', 'on', 'yes') else '关'}",
          flush=True)

    async def run():
        async with serve(E, verses, memory=memory):
            await asyncio.Future()
    asyncio.run(run())


if __name__ == "__main__":
    main()
