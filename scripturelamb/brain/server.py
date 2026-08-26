# 薄 WebSocket 循环:解析入站 -> orchestrator.handle_inbound -> 逐条回发。
import contextlib, json
import websockets
from . import protocol, orchestrator
from .context import Context


def _make_handler(E, verses):
    async def handler(ws):
        ctx = Context()                 # 每个连接=一次会话,持短期记忆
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
async def serve(E, verses, host="0.0.0.0", port=8799):
    async with websockets.serve(_make_handler(E, verses), host, port) as srv:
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
    import asyncio
    from scripturelamb import index
    E, verses = index.load_index()
    _warmup()
    print("🧠 大脑 app 就绪,监听 ws://0.0.0.0:8799")

    async def run():
        async with serve(E, verses):
            await asyncio.Future()   # 永久运行
    asyncio.run(run())


if __name__ == "__main__":
    main()
