from scripturelamb.brain import orchestrator, tts as _tts_mod
from scripturelamb import app


def _no_tts(monkeypatch):
    # 默认关掉 TTS,专注文字链路
    monkeypatch.setattr(_tts_mod, "available", lambda: False)


def test_hello_acks_idle(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    outs = orchestrator.handle_inbound({"type": "hello", "caps": []}, None, sample_verses)
    assert outs == [{"type": "state", "phase": "idle"}]


def test_user_text_full_sequence(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    monkeypatch.setattr(app, "answer",
                        lambda q, E, v: ("神爱世人", "faith", [("约翰福音 3:16", "神爱世人", 1.0)]))
    outs = orchestrator.handle_inbound(
        {"type": "user_text", "text": "约翰福音3:16"}, None, sample_verses)
    kinds = [o["type"] for o in outs]
    assert kinds == ["state", "action", "say", "state"]          # 下行时序
    assert outs[0]["phase"] == "thinking" and outs[-1]["phase"] == "idle"
    assert outs[1] == {"type": "action", "emotion": "warm", "gesture": "nod",
                       "intensity": 0.6, "duration": 2.0}          # faith→warm(带强度/时长)
    assert outs[2]["text"] == "神爱世人"
    assert outs[2]["refs"] == ["约翰福音 3:16"]
    assert outs[2]["audio"] is None                              # 无 TTS → 纯文字


def test_touch_is_ignored(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    assert orchestrator.handle_inbound({"type": "touch", "spot": "head"}, None, sample_verses) == []


def test_unknown_type_returns_error(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    outs = orchestrator.handle_inbound({"type": "weird"}, None, sample_verses)
    assert outs[0]["type"] == "error"


from scripturelamb.brain import stt as _stt_mod


def test_audio_path_uses_stt(monkeypatch, sample_verses):
    monkeypatch.setattr(_tts_mod, "available", lambda: False)
    monkeypatch.setattr(_stt_mod, "transcribe", lambda pcm, rate=16000: "约翰福音3:16")
    monkeypatch.setattr(app, "answer",
                        lambda q, E, v: ("神爱世人", "faith", []))
    outs = orchestrator.handle_inbound(
        {"type": "audio", "format": "pcm16", "rate": 16000, "data": "AAAA"},
        None, sample_verses)
    assert [o["type"] for o in outs] == ["state", "action", "say", "state"]
    assert outs[2]["text"] == "神爱世人"


def test_say_includes_audio_when_tts_available(monkeypatch, sample_verses):
    monkeypatch.setattr(_tts_mod, "available", lambda: True)
    monkeypatch.setattr(_tts_mod, "synthesize", lambda text: b"WAVDATA")
    monkeypatch.setattr(app, "answer", lambda q, E, v: ("答", "life", []))
    outs = orchestrator.handle_inbound({"type": "user_text", "text": "hi"}, None, sample_verses)
    say = [o for o in outs if o["type"] == "say"][0]
    import base64
    assert base64.b64decode(say["audio"]) == b"WAVDATA"
