# WebSocket 服务:被动(用户)路径 + 主动(自发)后台循环,由 SessionState 仲裁。
# 保证:主动绝不覆盖/阻塞被动——被动置 busy、主动只在 not busy 时发;发送走同一把锁避免交错。
import asyncio, contextlib, json, os, random, time
import websockets
from . import protocol, orchestrator, proactive, initiative, vocabulary
from .context import Context

IDLE_THRESHOLD_S = float(os.environ.get("PROACTIVE_THRESHOLD_S", "180"))
IDLE_COOLDOWN_S = float(os.environ.get("PROACTIVE_COOLDOWN_S", "180"))


def _make_handler(E, verses, memory, idle_threshold, idle_cooldown):
    async def handler(ws):
        ctx = Context(memory=memory)                 # 每连接一次会话(短期);长期记忆跨连接共享
        state = proactive.SessionState(last_activity=time.monotonic(),
                                       last_proactive=time.monotonic())
        send_lock = asyncio.Lock()                   # 输出通道互斥,主动/被动不交错

        async def send_msgs(msgs):
            async with send_lock:
                for o in msgs:
                    await ws.send(json.dumps(o, ensure_ascii=False))

        # ---- 主动(自发)后台循环 ----
        async def gen(behavior):
            mems = memory.recent() if memory else []
            return await asyncio.to_thread(initiative.proactive, behavior, mems,
                                           orchestrator._world_ctx())

        async def send_proactive(behavior, text):
            g, i, d = vocabulary.style("warm")
            await send_msgs([protocol.action("warm", g, i, d),
                             protocol.say(text, None, [])])

        async def idle_loop():
            avoid = None
            while True:
                await asyncio.sleep(random.uniform(idle_threshold * 0.4, idle_threshold))  # 随机间隔
                try:
                    r = await proactive.tick(
                        state, gen=gen, send=send_proactive, clock=time.monotonic,
                        rng=random, threshold=idle_threshold, cooldown=idle_cooldown, avoid=avoid)
                    if r and r != "quiet":
                        avoid = r
                except Exception:
                    pass                             # 主动出错绝不影响被动

        idle_task = asyncio.create_task(idle_loop())

        # ---- 被动(用户)路径:最高优先级 ----
        try:
            async for raw in ws:
                state.busy = True                    # 抢占:一置 busy,主动就发不出去了
                try:
                    msg = protocol.parse_inbound(raw)
                    outs = await asyncio.to_thread(orchestrator.handle_inbound, msg, E, verses, ctx)
                except Exception as e:
                    outs = [protocol.error(str(e)), protocol.state("idle")]
                await send_msgs(outs)
                state.last_activity = time.monotonic()
                state.busy = False
        finally:
            idle_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await idle_task
    return handler


@contextlib.asynccontextmanager
async def serve(E, verses, host="0.0.0.0", port=8799, memory=None,
                idle_threshold=None, idle_cooldown=None):
    handler = _make_handler(E, verses, memory,
                            IDLE_THRESHOLD_S if idle_threshold is None else idle_threshold,
                            IDLE_COOLDOWN_S if idle_cooldown is None else idle_cooldown)
    async with websockets.serve(handler, host, port) as srv:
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

    async def run():
        async with serve(E, verses, memory=memory):
            await asyncio.Future()
    asyncio.run(run())


if __name__ == "__main__":
    main()
