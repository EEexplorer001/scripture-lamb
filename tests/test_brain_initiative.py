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
