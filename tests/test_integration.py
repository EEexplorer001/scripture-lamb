import pytest
from scripturelamb import app, router, index


def test_answer_crisis_short_circuits(monkeypatch, sample_verses):
    # 危机直接兜底,不应调用 classify / chat
    monkeypatch.setattr(router, "classify", lambda q: pytest.fail("不该调用 classify"))
    text, mode, hits = app.answer("我想结束自己的生命", None, sample_verses)
    assert mode == "crisis"
    assert "988" in text
    assert hits == []


def test_answer_faith_uses_reference_and_context(monkeypatch, sample_verses):
    captured = {}
    monkeypatch.setattr(router, "crisis_gate", lambda q: False)
    monkeypatch.setattr(router, "classify", lambda q: "faith")
    monkeypatch.setattr(index, "retrieve", lambda q, E, v, k=6: [])   # 只靠引用直查

    def fake_chat(messages, model=None):
        captured["user"] = messages[-1]["content"]; return "作答"
    monkeypatch.setattr(app, "chat", fake_chat)
    text, mode, hits = app.answer("约翰福音3:16讲什么", None, sample_verses)
    assert mode == "faith"
    assert "约翰福音 3:16" in captured["user"]        # 引用直查进了 context
    assert [h[0] for h in hits] == ["约翰福音 3:16"]


def test_answer_life_mode(monkeypatch, sample_verses):
    monkeypatch.setattr(router, "crisis_gate", lambda q: False)
    monkeypatch.setattr(router, "classify", lambda q: "life")
    monkeypatch.setattr(index, "retrieve", lambda q, E, v, k=6: [])
    monkeypatch.setattr(app, "chat", lambda messages, model=None: "煮个汤吧")
    text, mode, hits = app.answer("晚饭吃啥", None, sample_verses)
    assert mode == "life" and text == "煮个汤吧" and hits == []


def test_answer_professional_mode(monkeypatch, sample_verses):
    monkeypatch.setattr(router, "crisis_gate", lambda q: False)
    monkeypatch.setattr(router, "classify", lambda q: "professional")
    monkeypatch.setattr(app, "chat", lambda messages, model=None: "一般性说明")
    text, mode, hits = app.answer("报税问题", None, sample_verses)
    assert mode == "professional" and hits == []
