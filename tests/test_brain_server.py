import asyncio, json
import pytest

pytestmark = pytest.mark.integration


def _stream_answer(*chunks, mode="faith", hits=None):
    hits = hits or []
    return lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None: (mode, hits, iter(chunks))


def test_server_roundtrip_user_text_streaming(monkeypatch, sample_verses):
    # user_text 走流式:thinking → say_delta* → action → say_done → idle
    import websockets
    from scripturelamb.brain import server, tts as _tts
    from scripturelamb import app
    monkeypatch.setattr(_tts, "available", lambda: False)
    monkeypatch.setattr(app, "answer_stream", _stream_answer("神", "爱世人"))

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8799):
            async with websockets.connect("ws://127.0.0.1:8799") as ws:
                await ws.send(json.dumps({"type": "user_text", "text": "约3:16"}))
                got = []
                while True:
                    o = json.loads(await asyncio.wait_for(ws.recv(), 10))
                    got.append(o)
                    if o.get("type") == "state" and o.get("phase") == "idle":
                        return got

    outs = asyncio.run(scenario())
    types = [o["type"] for o in outs]
    assert types[0] == "state" and outs[0]["phase"] == "thinking"
    assert types[-1] == "state" and outs[-1]["phase"] == "idle"
    assert "".join(o["text"] for o in outs if o["type"] == "say_delta") == "神爱世人"   # 增量拼回全文
    done = [o for o in outs if o["type"] == "say_done"][0]
    assert done["text"] == "神爱世人"
    assert "action" in types


def test_hello_then_user_text_order_streaming(monkeypatch, sample_verses):
    # hello 先回 state(idle)(客户端必须消费,否则错位);随后 user_text 的流式序列
    import websockets
    from scripturelamb.brain import server, tts as _tts
    from scripturelamb import app
    monkeypatch.setattr(_tts, "available", lambda: False)
    monkeypatch.setattr(app, "answer_stream", _stream_answer("神爱世人"))

    async def scenario():
        async with server.serve(None, sample_verses, host="127.0.0.1", port=8793):
            async with websockets.connect("ws://127.0.0.1:8793") as ws:
                await ws.send(json.dumps({"type": "hello", "caps": []}))
                await ws.send(json.dumps({"type": "user_text", "text": "约3:16"}))
                got = []
                while True:
                    o = json.loads(await asyncio.wait_for(ws.recv(), 10))
                    got.append(o)
                    if len(got) > 1 and o.get("type") == "state" and o.get("phase") == "idle":
                        return got

    outs = asyncio.run(scenario())
    assert outs[0] == {"type": "state", "phase": "idle"}         # hello 的应答(消费掉,不错位)
    assert outs[1] == {"type": "state", "phase": "thinking"}     # 随后这一问
    assert [o for o in outs if o["type"] == "say_done"][0]["text"] == "神爱世人"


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
