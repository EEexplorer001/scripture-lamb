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
