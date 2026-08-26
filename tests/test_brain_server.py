import asyncio, json
import pytest

pytestmark = pytest.mark.integration


def test_server_roundtrip_user_text(monkeypatch, sample_verses):
    import websockets
    from scripturelamb.brain import server, tts as _tts
    from scripturelamb import app
    monkeypatch.setattr(_tts, "available", lambda: False)
    monkeypatch.setattr(app, "answer", lambda q, E, v: ("神爱世人", "faith", []))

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
