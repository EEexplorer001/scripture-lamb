from scripturelamb.brain import orchestrator, tts as _tts_mod, stt as _stt_mod
from scripturelamb.brain.context import Context
from scripturelamb import app


def _no_tts(monkeypatch):
    monkeypatch.setattr(_tts_mod, "available", lambda: False)


def _ctx():
    return Context()


def test_hello_acks_idle(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    outs = orchestrator.handle_inbound({"type": "hello", "caps": []}, None, sample_verses, _ctx())
    assert outs == [{"type": "state", "phase": "idle"}]


def test_user_text_full_sequence(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    monkeypatch.setattr(app, "answer",
                        lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None: ("神爱世人", "faith", [("约翰福音 3:16", "神爱世人", 1.0)]))
    monkeypatch.setattr(orchestrator.gesture, "decide", lambda e, rng=None: "nod")   # 固定动作以断言
    outs = orchestrator.handle_inbound(
        {"type": "user_text", "text": "约翰福音3:16"}, None, sample_verses, _ctx())
    assert [o["type"] for o in outs] == ["state", "action", "say", "state"]
    assert outs[0]["phase"] == "thinking" and outs[-1]["phase"] == "idle"
    assert outs[1] == {"type": "action", "emotion": "warm", "gesture": "nod",
                       "intensity": 0.6, "duration": 2.0, "origin": "reply"}
    assert outs[2]["text"] == "神爱世人"
    assert outs[2]["refs"] == ["约翰福音 3:16"]
    assert outs[2]["audio"] is None


def test_voice_command_produces_sound_and_gesture_downlinks(monkeypatch, sample_verses):
    # 语音指令(play_sound/do_gesture)被触发 → orchestrator 追加 sound / 纯动作 下行(与回复解耦)
    _no_tts(monkeypatch)

    def fake_answer(q, E, v, history=None, memories=None, time_ctx=None, commands=None):
        if commands is not None:
            commands.append({"kind": "sound", "name": "joyful"})
            commands.append({"kind": "gesture", "gesture": "nod"})
        return ("好呀", "life", [])
    monkeypatch.setattr(app, "answer", fake_answer)
    outs = orchestrator.handle_inbound(
        {"type": "user_text", "text": "发个开心声音再点头"}, None, sample_verses, _ctx())
    snd = [o for o in outs if o["type"] == "sound"]
    assert snd and snd[0] == {"type": "sound", "name": "joyful", "origin": "command"}
    cmd_act = [o for o in outs if o["type"] == "action" and o.get("origin") == "command"]
    assert cmd_act and cmd_act[0]["gesture"] == "nod"


def test_iter_inbound_streams_sequence(monkeypatch, sample_verses):
    # 流式:thinking → say_delta* → action → say_done → idle;增量拼回全文
    _no_tts(monkeypatch)
    monkeypatch.setattr(app, "answer_stream",
                        lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None:
                        ("life", [], iter(["神", "爱世人"])))
    outs = list(orchestrator.iter_inbound({"type": "user_text", "text": "hi"}, None, sample_verses, _ctx()))
    types = [o["type"] for o in outs]
    assert types[0] == "state" and outs[0]["phase"] == "thinking"
    assert types[-1] == "state" and outs[-1]["phase"] == "idle"
    assert [o["text"] for o in outs if o["type"] == "say_delta"] == ["神", "爱世人"]
    done = [o for o in outs if o["type"] == "say_done"][0]
    assert done["text"] == "神爱世人" and done["audio"] is None   # tts 不可用 → audio None
    assert "action" in types


def test_empty_transcription_yields_idle_only(monkeypatch, sample_verses):
    # 空识别(幻觉/静音过滤后)→ 不回显、不作答,但**必须发 state(idle)** 解闸,
    # 否则身体 brain_busy 卡死、之后彻底不听(=那个语音回归)。★钉死回归★
    _no_tts(monkeypatch)
    monkeypatch.setattr(_stt_mod, "transcribe", lambda pcm, rate=16000: "")
    outs = list(orchestrator.iter_inbound(
        {"type": "audio", "data": "AAAA", "rate": 16000}, None, sample_verses, _ctx()))
    assert outs == [{"type": "state", "phase": "idle"}]


def test_touch_is_ignored(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    assert orchestrator.handle_inbound({"type": "touch", "spot": "head"}, None, sample_verses, _ctx()) == []


def test_unknown_type_returns_error(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    outs = orchestrator.handle_inbound({"type": "weird"}, None, sample_verses, _ctx())
    assert outs[0]["type"] == "error"


def test_audio_path_uses_stt(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    monkeypatch.setattr(_stt_mod, "transcribe", lambda pcm, rate=16000: "约翰福音3:16")
    monkeypatch.setattr(app, "answer", lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None: ("神爱世人", "faith", []))
    outs = orchestrator.handle_inbound(
        {"type": "audio", "format": "pcm16", "rate": 16000, "data": "AAAA"},
        None, sample_verses, _ctx())
    assert [o["type"] for o in outs] == ["heard", "state", "action", "say", "state"]  # 先回显识别文字
    assert outs[0] == {"type": "heard", "text": "约翰福音3:16"}
    assert outs[3]["text"] == "神爱世人"


def test_say_includes_audio_when_tts_available(monkeypatch, sample_verses):
    monkeypatch.setattr(_tts_mod, "available", lambda: True)
    monkeypatch.setattr(_tts_mod, "synthesize", lambda text: b"WAVDATA")
    monkeypatch.setattr(app, "answer", lambda q, E, v, history=None, memories=None, time_ctx=None, commands=None: ("答", "life", []))
    outs = orchestrator.handle_inbound({"type": "user_text", "text": "hi"}, None, sample_verses, _ctx())
    say = [o for o in outs if o["type"] == "say"][0]
    import base64
    assert base64.b64decode(say["audio"]) == b"WAVDATA"


def test_multi_turn_accumulates_and_passes_history(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    seen = []

    def fake_answer(q, E, v, history=None, memories=None, time_ctx=None, commands=None):
        seen.append(history)
        return (f"R:{q}", "life", [])
    monkeypatch.setattr(app, "answer", fake_answer)
    ctx = Context()
    orchestrator.handle_inbound({"type": "user_text", "text": "A"}, None, sample_verses, ctx)
    orchestrator.handle_inbound({"type": "user_text", "text": "B"}, None, sample_verses, ctx)
    assert seen[0] == []                                          # 第1轮无历史
    assert seen[1] == [{"role": "user", "content": "A"},         # 第2轮带上第1轮
                       {"role": "assistant", "content": "R:A"}]


class _FakeMem:
    def __init__(self):
        self.retrieved = []
        self.remembered = []
        self.facts = ["用户名叫张语孟"]

    def retrieve(self, q, k=5):
        self.retrieved.append(q)
        return ["用户名叫张语孟"]

    def remember_from(self, u, a=""):
        self.remembered.append((u, a))

    def recent(self, n=5):
        return self.facts[-n:]


def test_long_term_memory_retrieved_and_stored(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    seen = {}

    def fake_answer(q, E, v, history=None, memories=None, time_ctx=None, commands=None):
        seen["memories"] = memories
        return ("答", "life", [])
    monkeypatch.setattr(app, "answer", fake_answer)
    fm = _FakeMem()
    ctx = Context(memory=fm)
    orchestrator.handle_inbound({"type": "user_text", "text": "我叫什么"}, None, sample_verses, ctx)
    assert fm.retrieved == ["我叫什么"]                       # 答前检索
    assert seen["memories"] == ["用户名叫张语孟"]             # 检索到的记忆注入了 answer
    assert fm.remembered == [("我叫什么", "答")]              # 答后入库


def test_hello_greets_when_memory_present(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    monkeypatch.setattr(orchestrator.initiative, "greeting", lambda mem, t="": "早呀张语孟!")
    ctx = Context(memory=_FakeMem())
    outs = orchestrator.handle_inbound({"type": "hello"}, None, sample_verses, ctx)
    assert [o["type"] for o in outs] == ["state", "action", "say", "state"]
    assert outs[2]["text"] == "早呀张语孟!"                    # 连上即主动问候


def test_hello_no_memory_just_idle(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    outs = orchestrator.handle_inbound({"type": "hello"}, None, sample_verses, Context())
    assert outs == [{"type": "state", "phase": "idle"}]        # 不认识→不主动


def test_hello_greets_gesture_only_when_speech_off(monkeypatch, sample_verses):
    _no_tts(monkeypatch)
    ctx = Context(memory=_FakeMem(), allow_speech=False)      # 关了主动说话
    outs = orchestrator.handle_inbound({"type": "hello"}, None, sample_verses, ctx)
    assert not any(o["type"] == "say" for o in outs)          # ★问候不说话★
    assert any(o["type"] == "action" and o["origin"] == "proactive" for o in outs)  # 但有主动动作
