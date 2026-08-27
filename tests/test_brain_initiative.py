from scripturelamb.brain import initiative


def test_greeting_passes_memories_and_time(monkeypatch):
    captured = {}

    def fake_chat(msgs, model=None):
        captured["u"] = msgs[-1]["content"]
        return "早呀张语孟!"
    monkeypatch.setattr(initiative, "chat", fake_chat)
    out = initiative.greeting(["用户名叫张语孟", "昨天说有点累"], "当前:早上")
    assert out == "早呀张语孟!"
    assert "张语孟" in captured["u"] and "早上" in captured["u"]


def test_greeting_falls_back_on_error(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(initiative, "chat", boom)
    assert initiative.greeting([], "") == "🐑 你好呀,我在呢。"


def test_proactive_quiet_returns_none():
    assert initiative.proactive("quiet", ["x"], "当前:晚上") is None


def test_proactive_generates_utterance(monkeypatch):
    captured = {}

    def fake_chat(msgs, model=None):
        captured["sys"] = msgs[0]["content"]
        captured["u"] = msgs[-1]["content"]
        return "在忙吗?想起你说今天有点累。"
    monkeypatch.setattr(initiative, "chat", fake_chat)
    out = initiative.proactive("recall", ["今天有点累"], "当前:晚上")
    assert out == "在忙吗?想起你说今天有点累。"
    assert "今天有点累" in captured["u"] and "晚上" in captured["u"]
    assert "编造" in captured["sys"]              # 接地纪律在系统提示里


def test_proactive_falls_back_none_on_error(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(initiative, "chat", boom)
    assert initiative.proactive("check_in", [], "") is None
