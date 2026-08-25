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
    assert outs[1] == {"type": "action", "emotion": "warm", "gesture": "nod"}  # faith→warm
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
