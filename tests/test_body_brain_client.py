import asyncio
from scripturelamb.body.brain_client import Failover, LocalBrainAdapter
from scripturelamb.body.reflex_brain import LocalReflexBrain


def _run(coro):
    return asyncio.run(coro)


def test_failover_fires_only_on_transition():
    events = []
    f = Failover(on_switch=lambda up: events.append(up))
    assert f.online is True
    f.mark_up()                       # 本就在线 → 不触发
    assert events == []
    f.mark_down()                     # 在线→离线,触发 False
    f.mark_down()                     # 已离线,不重复
    f.mark_up()                       # 离线→在线,触发 True
    assert events == [False, True]
    assert f.online is True


def test_local_adapter_text_uses_reflex_and_speaks(sample_verses):
    played, emitted = [], []

    async def play(a):
        played.append(a)

    adapter = LocalBrainAdapter(
        LocalReflexBrain(sample_verses),
        synthesize=lambda t: b"AUDIO:" + t.encode("utf-8"), play=play,
        emit=lambda role, text, refs: emitted.append((role, text)))
    _run(adapter.on_text("念约翰福音3:16"))
    assert any(role == "local" and "世人" in text for role, text in emitted)
    assert played and played[0].startswith(b"AUDIO:")     # 本地合成 + 出声


def test_local_adapter_audio_transcribes_then_reflex(sample_verses):
    emitted = []

    async def play(a):
        pass

    adapter = LocalBrainAdapter(
        LocalReflexBrain(sample_verses),
        transcribe=lambda wav: "你好", synthesize=lambda t: None, play=play,
        emit=lambda role, text, refs: emitted.append((role, text)))
    _run(adapter.on_audio(b"WAVBYTES"))
    roles = [r for r, _ in emitted]
    assert roles.index("heard") < roles.index("local")    # 先回显识别文字,再本地作答


def test_local_adapter_survives_missing_synth(sample_verses):
    # 没有本地 TTS(synthesize=None)也不能崩,照样出文字陪伴
    emitted = []
    adapter = LocalBrainAdapter(LocalReflexBrain(sample_verses),
                                emit=lambda role, text, refs: emitted.append(role))
    _run(adapter.on_text("你好"))
    assert "local" in emitted
