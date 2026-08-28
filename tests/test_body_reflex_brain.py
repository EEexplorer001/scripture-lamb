# 降级本地脑:纯逻辑,不依赖 Ollama/numpy(离线也能跑)。
from scripturelamb.body.reflex_brain import LocalReflexBrain


def test_scripture_lookup_reads_verse(sample_verses):
    # 经文直查命中 → 念出经文原文(中文半),refs 命中,emotion=reverent。无需模型。
    r = LocalReflexBrain(sample_verses).respond("念约翰福音3:16")
    assert any("约翰福音" in x and "3:16" in x for x in r["refs"])
    assert "世人" in r["text"]                       # 念出了经文原文
    assert "|" not in r["text"]                       # 只念中文半,不带英文
    assert r["emotion"] == "reverent"


def test_range_lookup_reads_multiple(sample_verses):
    r = LocalReflexBrain(sample_verses).respond("约翰福音3:16-17")
    assert len(r["refs"]) >= 2                         # 16 和 17 都念


def test_greeting_template(sample_verses):
    r = LocalReflexBrain(sample_verses).respond("你好")
    assert r["text"] and r["refs"] == [] and r["emotion"] == "warm"


def test_goodnight_template(sample_verses):
    r = LocalReflexBrain(sample_verses).respond("我要睡了,晚安")
    assert "晚安" in r["text"]


def test_comfort_template(sample_verses):
    r = LocalReflexBrain(sample_verses).respond("我今天好累好难过")
    assert r["emotion"] == "comforting"


def test_fallback_is_honest_about_offline(sample_verses):
    # 答不了的(神学难题)→ 兜底,且诚实说明"主脑不在",不假装能答
    r = LocalReflexBrain(sample_verses).respond("请详细解释预定论和自由意志的张力")
    assert r["emotion"] == "comforting"
    assert ("主脑" in r["text"] or "连不上" in r["text"])   # 诚实,不冒充全脑
    assert r["refs"] == []


def test_no_ollama_needed():
    # 纯逻辑保证:reflex_brain 的 import 里没有 numpy/client/index(离线可用)。
    # 查真实 import 语句(AST),不做源码子串匹配(会误伤注释里提到的词)。
    import ast
    import scripturelamb.body.reflex_brain as rb
    tree = ast.parse(open(rb.__file__, encoding="utf-8").read())
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules += [n.name for n in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules.append(node.module or "")
    joined = " ".join(modules)
    assert "numpy" not in joined and "client" not in joined and "index" not in joined
