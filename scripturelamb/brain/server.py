# 薄 WebSocket 循环:解析入站 -> orchestrator.handle_inbound -> 逐条回发。
import contextlib, json
import websockets
from . import protocol, orchestrator


def _make_handler(E, verses):
    async def handler(ws):
        async for raw in ws:
            try:
                msg = protocol.parse_inbound(raw)
                outs = orchestrator.handle_inbound(msg, E, verses)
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


def main():
    import asyncio
    from scripturelamb import index
    E, verses = index.load_index()
    print("🧠 大脑 app 就绪,监听 ws://0.0.0.0:8799")

    async def run():
        async with serve(E, verses):
            await asyncio.Future()   # 永久运行
    asyncio.run(run())


if __name__ == "__main__":
    main()
