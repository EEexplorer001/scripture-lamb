# 薄 WebSocket 循环:解析入站 -> orchestrator.handle_inbound -> 逐条回发。
import contextlib, json
import websockets
from . import protocol, orchestrator
from .context import Context


def _make_handler(E, verses, memory=None):
    async def handler(ws):
        ctx = Context(memory=memory)    # 每连接=一次会话(短期);长期记忆 memory 跨连接共享
        async for raw in ws:
            try:
                msg = protocol.parse_inbound(raw)
                outs = orchestrator.handle_inbound(msg, E, verses, ctx)
            except Exception as e:
                # 任何失败都回错误 + idle,别让身体端一直干等
                outs = [protocol.error(str(e)), protocol.state("idle")]
            for o in outs:
                await ws.send(json.dumps(o, ensure_ascii=False))
    return handler


@contextlib.asynccontextmanager
async def serve(E, verses, host="0.0.0.0", port=8799, memory=None):
    async with websockets.serve(_make_handler(E, verses, memory), host, port) as srv:
        yield srv


def _warmup():
    # 预热:把 embedding + chat 模型先加载进内存,避免第一个用户问题吃冷启动(实测 ~8s)。
    from scripturelamb import client
    print("预热模型中(首次加载,请稍候)…", flush=True)
    try:
        client.embed(["预热"])
        client.chat([{"role": "user", "content": "你好"}])
    except Exception as e:
        print(f"[预热跳过] {e}", flush=True)


def main():
    import asyncio, os
    from scripturelamb import index
    from .memory import MemoryStore
    E, verses = index.load_index()
    mem_path = os.environ.get("MEMORY_PATH", os.path.join(index.BASE, "data", "memory"))
    memory = MemoryStore(mem_path)   # 跨会话持久,启动即加载已有记忆
    _warmup()
    print(f"🧠 大脑 app 就绪,监听 ws://0.0.0.0:8799(长期记忆:{len(memory.facts)} 条)")

    async def run():
        async with serve(E, verses, memory=memory):
            await asyncio.Future()   # 永久运行
    asyncio.run(run())


if __name__ == "__main__":
    main()
