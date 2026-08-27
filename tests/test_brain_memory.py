import numpy as np
from scripturelamb.brain import memory as mem


def _fake_embed(texts):
    # 确定性向量:名字类→[1,0,0],茶类→[0,1,0],其余→[0,0,1]
    out = []
    for t in texts:
        if any(w in t for w in ("张语孟", "名字", "叫什么")):
            out.append([1.0, 0.0, 0.0])
        elif any(w in t for w in ("茶", "喝")):
            out.append([0.0, 1.0, 0.0])
        else:
            out.append([0.0, 0.0, 1.0])
    return np.array(out, dtype="float32")


def test_add_and_retrieve(monkeypatch, tmp_path):
    monkeypatch.setattr(mem, "embed", _fake_embed)
    s = mem.MemoryStore(str(tmp_path))
    s.add("用户名叫张语孟")
    s.add("用户喜欢喝茶")
    assert s.retrieve("我叫什么名字", k=1) == ["用户名叫张语孟"]
    assert s.retrieve("想喝点什么", k=1) == ["用户喜欢喝茶"]


def test_empty_retrieve(monkeypatch, tmp_path):
    monkeypatch.setattr(mem, "embed", _fake_embed)
    assert mem.MemoryStore(str(tmp_path)).retrieve("x") == []


def test_persistence_across_sessions(monkeypatch, tmp_path):
    monkeypatch.setattr(mem, "embed", _fake_embed)
    s1 = mem.MemoryStore(str(tmp_path))
    s1.add("用户名叫张语孟")
    s2 = mem.MemoryStore(str(tmp_path))          # 新"会话":重新从磁盘加载
    assert s2.facts == ["用户名叫张语孟"]
    assert s2.retrieve("名字", k=1) == ["用户名叫张语孟"]


def test_add_empty_is_noop(monkeypatch, tmp_path):
    monkeypatch.setattr(mem, "embed", _fake_embed)
    s = mem.MemoryStore(str(tmp_path))
    s.add("   ")
    assert s.facts == []


def test_extract_parses_lines(monkeypatch):
    monkeypatch.setattr(mem, "chat",
                        lambda msgs, model=None: "用户名叫张语孟\n'语'取自《论语》\n'孟'取自《孟子》")
    facts = mem.extract_facts("我叫张语孟,论语的语孟子的孟", "")
    assert facts == ["用户名叫张语孟", "'语'取自《论语》", "'孟'取自《孟子》"]


def test_extract_none_returns_empty(monkeypatch):
    monkeypatch.setattr(mem, "chat", lambda msgs, model=None: "无")
    assert mem.extract_facts("嗯嗯", "") == []


def test_extract_strips_bullets(monkeypatch):
    monkeypatch.setattr(mem, "chat", lambda msgs, model=None: "- 用户喜欢喝茶\n* 用户在深圳")
    assert mem.extract_facts("...", "") == ["用户喜欢喝茶", "用户在深圳"]


def test_extract_handles_chat_error(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(mem, "chat", boom)
    assert mem.extract_facts("x") == []


def test_remember_from_extracts_and_adds(monkeypatch, tmp_path):
    monkeypatch.setattr(mem, "embed", _fake_embed)
    monkeypatch.setattr(mem, "chat", lambda msgs, model=None: "用户名叫张语孟")
    s = mem.MemoryStore(str(tmp_path))
    s.remember_from("我叫张语孟", "你好")
    assert s.facts == ["用户名叫张语孟"]


def test_recent(monkeypatch, tmp_path):
    monkeypatch.setattr(mem, "embed", _fake_embed)
    s = mem.MemoryStore(str(tmp_path))
    for t in ("a张语孟", "b茶", "c张语孟"):
        s.add(t)
    assert s.recent(2) == ["b茶", "c张语孟"]
