import asyncio, json
import pytest

pytestmark = pytest.mark.integration


def test_server_roundtrip_user_text(monkeypatch, sample_verses):
    import websockets
    from scripturelamb.brain import server, tts as _tts
    from scripturelamb import app
    monkeypatch.setattr(_tts, "available", lambda: False)
    monkeypatch.setattr(app, "answer", lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None: ("神爱世人", "faith", []))

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8799):
            async with websockets.connect("ws://127.0.0.1:8799") as ws:
                await ws.send(json.dumps({"type": "user_text", "text": "约3:16"}))
                got = []
                for _ in range(4):
                    got.append(json.loads(await asyncio.wait_for(ws.recv(), 10)))
                return got

    outs = asyncio.run(scenario())
    assert [o["type"] for o in outs] == ["state", "action", "say", "state"]
    assert outs[2]["text"] == "神爱世人"


def test_hello_then_user_text_full_message_order(monkeypatch, sample_verses):
    # 复刻真实客户端顺序:先 hello 再 user_text。
    # hello 会先回一个 state(idle) —— 客户端【必须消费它】,否则会和后续问题的消息
    # 错位一格(曾导致"第一个问题永远卡住")。本测试锁定完整下行顺序。
    import websockets
    from scripturelamb.brain import server, tts as _tts
    from scripturelamb import app
    monkeypatch.setattr(_tts, "available", lambda: False)
    monkeypatch.setattr(app, "answer", lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None: ("神爱世人", "faith", []))

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8793):
            async with websockets.connect("ws://127.0.0.1:8793") as ws:
                await ws.send(json.dumps({"type": "hello", "caps": []}))
                await ws.send(json.dumps({"type": "user_text", "text": "约3:16"}))
                got = []
                for _ in range(5):
                    got.append(json.loads(await asyncio.wait_for(ws.recv(), 10)))
                return got

    outs = asyncio.run(scenario())
    # hello 的 idle 在最前;随后才是这一问的 thinking/action/say/idle
    assert outs[0] == {"type": "state", "phase": "idle"}         # hello 的应答
    assert [o["type"] for o in outs[1:]] == ["state", "action", "say", "state"]
    assert outs[1]["phase"] == "thinking" and outs[4]["phase"] == "idle"
    assert outs[3]["text"] == "神爱世人"


def test_server_fires_proactive_when_idle(monkeypatch, sample_verses):
    # 静默时,后台主动循环应自发下发一句(用短阈值 + 打桩 choose/proactive 令其确定)
    import websockets
    from scripturelamb.brain import server, proactive, initiative, tts as _tts
    monkeypatch.setattr(_tts, "available", lambda: False)          # 别在测试里真调 say
    monkeypatch.setattr(proactive, "choose", lambda rng, **kw: "check_in")
    monkeypatch.setattr(initiative, "proactive", lambda b, m, w="": "在吗?想你了。")

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8785,
                                memory=None, idle_threshold=0.02, idle_cooldown=0.0):
            async with websockets.connect("ws://127.0.0.1:8785") as ws:
                await ws.send(json.dumps({"type": "hello"}))
                for _ in range(40):
                    o = json.loads(await asyncio.wait_for(ws.recv(), 3))
                    if o["type"] == "say":
                        return o["text"]
        return None

    assert asyncio.run(scenario()) == "在吗?想你了。"


def test_listening_signal_emits_listening_state(monkeypatch, sample_verses):
    # 身体上行 listening(人声起始)→ 大脑广播 state("listening"),不进 orchestrator。
    import websockets
    from scripturelamb.brain import server, tts as _tts
    monkeypatch.setattr(_tts, "available", lambda: False)

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8787):
            async with websockets.connect("ws://127.0.0.1:8787") as ws:
                await ws.send(json.dumps({"type": "listening"}))
                return json.loads(await asyncio.wait_for(ws.recv(), 10))

    assert asyncio.run(scenario()) == {"type": "state", "phase": "listening"}


def test_config_message_hot_updates_runtime(monkeypatch, sample_verses):
    # config 上行热更新:world_sense / voice_commands 进程级开关即时生效(不重启)
    import websockets
    from scripturelamb.brain import server, tts as _tts, world, commands
    monkeypatch.setattr(_tts, "available", lambda: False)

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8781):
            async with websockets.connect("ws://127.0.0.1:8781") as ws:
                await ws.send(json.dumps({"type": "config", "world_sense": True,
                                          "voice_commands": True, "activity": 0.9}))
                await asyncio.sleep(0.3)                # 让服务端处理 config

    try:
        asyncio.run(scenario())
        assert world.enabled() is True and commands.enabled() is True
    finally:
        world.set_runtime(None)                        # 复位进程级开关
        commands.set_enabled(False)
