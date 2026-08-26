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
