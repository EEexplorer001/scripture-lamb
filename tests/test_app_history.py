from scripturelamb import app, router, index


def _stub_life(monkeypatch):
    monkeypatch.setattr(router, "crisis_gate", lambda q: False)
    monkeypatch.setattr(router, "classify", lambda q: "life")
    monkeypatch.setattr(index, "retrieve", lambda q, E, v, k=3: [])


def test_answer_inserts_history_between_system_and_user(monkeypatch, sample_verses):
    _stub_life(monkeypatch)
    captured = {}
    monkeypatch.setattr(app, "chat", lambda msgs, model=None: captured.setdefault("m", msgs) or "ok")
    hist = [{"role": "user", "content": "A"}, {"role": "assistant", "content": "R1"}]
    app.answer("B", None, sample_verses, history=hist)
    assert [m["role"] for m in captured["m"]] == ["system", "user", "assistant", "user"]
    assert captured["m"][1:3] == hist                       # 历史夹在 system 与当前 user 之间
    assert captured["m"][-1]["content"].endswith("") and "B" in captured["m"][-1]["content"]


def test_answer_without_history_is_system_then_user(monkeypatch, sample_verses):
    _stub_life(monkeypatch)
    captured = {}
    monkeypatch.setattr(app, "chat", lambda msgs, model=None: captured.setdefault("m", msgs) or "ok")
    app.answer("B", None, sample_verses)                     # 不传 history
    assert [m["role"] for m in captured["m"]] == ["system", "user"]


def test_answer_injects_memories_into_system(monkeypatch, sample_verses):
    _stub_life(monkeypatch)
    captured = {}
    monkeypatch.setattr(app, "chat", lambda msgs, model=None: captured.setdefault("m", msgs) or "ok")
    app.answer("B", None, sample_verses, memories=["用户名叫张语孟", "'语'取自《论语》"])
    sys = captured["m"][0]
    assert sys["role"] == "system"
    assert "张语孟" in sys["content"] and "论语" in sys["content"]


def test_answer_no_memories_leaves_system_plain(monkeypatch, sample_verses):
    _stub_life(monkeypatch)
    captured = {}
    monkeypatch.setattr(app, "chat", lambda msgs, model=None: captured.setdefault("m", msgs) or "ok")
    app.answer("B", None, sample_verses)
    assert "关于对方你已知道" not in captured["m"][0]["content"]


def test_answer_injects_time_into_system(monkeypatch, sample_verses):
    _stub_life(monkeypatch)
    captured = {}
    monkeypatch.setattr(app, "chat", lambda msgs, model=None: captured.setdefault("m", msgs) or "ok")
    app.answer("B", None, sample_verses, time_ctx="当前:2026年8月27日 周四 晚上")
    sysmsg = captured["m"][0]["content"]
    assert "当前时间" in sysmsg and "晚上" in sysmsg
