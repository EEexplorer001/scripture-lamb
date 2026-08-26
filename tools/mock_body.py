#!/usr/bin/env python3
# 模拟身体:命令行打字 -> 发给大脑 app -> 打印下行消息(替代真机器人做端到端体验)
import asyncio, json, sys
import websockets

URL = sys.argv[1] if len(sys.argv) > 1 else "ws://127.0.0.1:8799"


async def main():
    async with websockets.connect(URL) as ws:
        await ws.send(json.dumps({"type": "hello", "caps": ["screen", "speaker"]}))
        await ws.recv()   # 必须读走握手应答(state idle),否则它会被当成第一个问题的结束符,造成消息错位一格
        print("已连大脑。输入问题(:q 退出)")
        loop = asyncio.get_event_loop()
        while True:
            q = await loop.run_in_executor(None, input, "\n你:")
            if q.strip() in (":q", "quit", "exit"):
                break
            await ws.send(json.dumps({"type": "user_text", "text": q}))
            print("🧠 (思考中…)")
            while True:
                o = json.loads(await ws.recv())
                if o["type"] == "action":
                    print(f"  [表情 {o['emotion']} / 动作 {o['gesture']} / "
                          f"强度 {o['intensity']} / 时长 {o['duration']}s]")
                elif o["type"] == "say":
                    print(f"🧠 {o['text']}")
                    if o.get("refs"):
                        print("   参考:", ", ".join(o["refs"]))
                elif o["type"] == "error":
                    print(f"⚠️ 出错:{o['message']}")
                elif o["type"] == "state" and o["phase"] == "idle":
                    break


if __name__ == "__main__":
    asyncio.run(main())
