# 伙伴模式(Companion Router)Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 给读经小羊加一层路由,使其对危机/专业/信仰/生活四类输入走不同语气与护栏,既能严谨答神学,又在生活话题上像自然温暖的伙伴。

**Architecture:** 危机用确定性关键词硬兜底,其余三类用本地 LLM 轻量分类;把现有单文件 `rag_qa.py` 拆成 `scripturelamb/` 小包(client / index / router / prompts / app),纯逻辑与模型调用分离以便测试;`rag_qa.py` 退化为薄入口保持旧命令可用。

**Tech Stack:** Python 3.14 + numpy(已装)、pytest(本计划新增)、本地 Ollama(qwen2.5 + bge-m3)。

---

## 文件结构

```
scripturelamb/
  __init__.py
  client.py    # Ollama HTTP:post/chat/embed + 配置(OLLAMA_URL/CHAT_MODEL/EMBED_MODEL)
  index.py     # load_bible/build_index/load_index/retrieve + parse_refs/lookup_refs/merge_hits
  router.py    # crisis_gate(纯) + classify(LLM)
  prompts.py   # 人设 + build_faith/life/professional_prompt + build_crisis_response(纯)
  app.py       # answer 编排(路由→处理器)+ main REPL
rag_qa.py      # 薄入口: from scripturelamb.app import main; main()
tests/
  conftest.py
  test_index.py
  test_router.py
  test_prompts.py
  test_integration.py   # 需 Ollama,标记 integration
pytest.ini
```

纯函数(无需模型,快测):`parse_refs`、`lookup_refs`、`merge_hits`、`crisis_gate`、`build_faith_prompt`、`build_life_prompt`、`build_professional_prompt`、`build_crisis_response`。
需模型(标记 integration):`classify`、`embed`/`retrieve`、`answer` 的 LLM 调用。

---

## Task 0: 测试工具与包骨架

**Files:**
- Create: `pytest.ini`
- Create: `scripturelamb/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: 安装 pytest 到 venv**

Run: `cd ~/my_projects/scripture-lamb && ./.venv/bin/pip install pytest`
Expected: 安装成功,`pytest-8.x` 之类。

- [ ] **Step 2: 写 `pytest.ini`(定义 integration 标记,默认可跳过)**

```ini
[pytest]
markers =
    integration: 需要本地 Ollama 运行的测试(用 -m "not integration" 跳过)
testpaths = tests
```

- [ ] **Step 3: 建空包与共享 fixture**

`scripturelamb/__init__.py`:
```python
# 读经小羊 · 包入口
```

`tests/conftest.py`:
```python
import pytest

@pytest.fixture
def sample_verses():
    # 最小样本:字段与 data/bible.json 一致(ref/ref_en/text)
    return [
        {"ref": "约翰福音 3:16", "ref_en": "John 3:16",
         "text": "神爱世人,甚至将他的独生子赐给他们  |  For God so loved the world"},
        {"ref": "约翰福音 3:17", "ref_en": "John 3:17",
         "text": "因为神差他的儿子降世,不是要定世人的罪  |  For God did not send his Son to condemn"},
        {"ref": "诗篇 23:1", "ref_en": "Psalms 23:1",
         "text": "耶和华是我的牧者,我必不至缺乏  |  Yahweh is my shepherd"},
    ]
```

- [ ] **Step 4: 验证 pytest 能收集(暂无用例)**

Run: `cd ~/my_projects/scripture-lamb && ./.venv/bin/pytest -q`
Expected: `no tests ran`(不报错即可)。

- [ ] **Step 5: Commit**

```bash
cd ~/my_projects/scripture-lamb
git add pytest.ini scripturelamb/__init__.py tests/conftest.py
git commit -m "test: add pytest tooling and package skeleton"
```

---

## Task 1: 抽取 `client.py`(Ollama HTTP)

把现 `rag_qa.py` 里的 `_post`/`embed` 与配置迁到 `client.py`,重命名 `_post`→`post`,新增 `chat`。

**Files:**
- Create: `scripturelamb/client.py`
- Test: `tests/test_client.py`

- [ ] **Step 1: 写失败测试(配置常量 + 函数存在)**

`tests/test_client.py`:
```python
from scripturelamb import client

def test_config_defaults():
    assert client.OLLAMA.startswith("http")
    assert client.CHAT_MODEL          # 非空
    assert client.EMBED_MODEL == "bge-m3"

def test_callables_exist():
    assert callable(client.post)
    assert callable(client.chat)
    assert callable(client.embed)
```

- [ ] **Step 2: 运行确认失败**

Run: `./.venv/bin/pytest tests/test_client.py -q`
Expected: FAIL(`ModuleNotFoundError: scripturelamb.client`)

- [ ] **Step 3: 实现 `client.py`**

```python
# Ollama 本地 HTTP 客户端 + 全局模型配置
import json, os, urllib.request, urllib.error
import numpy as np

OLLAMA      = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL  = os.environ.get("CHAT_MODEL", "qwen2.5:14b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")

def post(path, payload):
    req = urllib.request.Request(OLLAMA + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))

def chat(messages, model=None):
    resp = post("/api/chat", {"model": model or CHAT_MODEL,
                              "stream": False, "messages": messages})
    return resp["message"]["content"]

def embed(texts):
    out = post("/api/embed", {"model": EMBED_MODEL, "input": texts})
    return np.array(out["embeddings"], dtype="float32")
```

- [ ] **Step 4: 运行确认通过**

Run: `./.venv/bin/pytest tests/test_client.py -q`
Expected: PASS(2 passed)

- [ ] **Step 5: Commit**

```bash
git add scripturelamb/client.py tests/test_client.py
git commit -m "feat: extract Ollama client (post/chat/embed)"
```

---

## Task 2: `index.py`(检索 + 引用直查 + 合并)

迁移检索逻辑并把 `merge_hits` 抽成纯函数。

**Files:**
- Create: `scripturelamb/index.py`
- Test: `tests/test_index.py`

- [ ] **Step 1: 写失败测试(纯函数:parse_refs / lookup_refs / merge_hits)**

`tests/test_index.py`:
```python
from scripturelamb import index

def test_parse_refs_single():
    names = ["约翰福音", "诗篇"]
    assert index.parse_refs("约翰福音3:16在讲什么", names) == [("约翰福音", 3, 16, 16)]

def test_parse_refs_chinese_chapter_verse():
    assert index.parse_refs("约翰福音 3章16节", ["约翰福音"]) == [("约翰福音", 3, 16, 16)]

def test_parse_refs_range():
    assert index.parse_refs("约翰福音3:16-18", ["约翰福音"]) == [("约翰福音", 3, 16, 18)]

def test_parse_refs_content_only_no_match():
    assert index.parse_refs("神爱世人", ["约翰福音"]) == []

def test_lookup_refs_exact(sample_verses):
    hits = index.lookup_refs("约翰福音3:16在讲什么", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16"]

def test_lookup_refs_range(sample_verses):
    hits = index.lookup_refs("约翰福音3:16-17", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16", "约翰福音 3:17"]

def test_lookup_refs_english(sample_verses):
    hits = index.lookup_refs("John 3:16", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16"]

def test_merge_hits_ref_first_and_dedup(sample_verses):
    ref_hits = [sample_verses[0]]  # 约翰福音 3:16
    sem_hits = [("约翰福音 3:16", "dup", 0.9), ("诗篇 23:1", "牧者", 0.7)]
    merged = index.merge_hits(ref_hits, sem_hits)
    assert merged[0][0] == "约翰福音 3:16" and merged[0][2] == 1.0   # 引用优先,分数置 1.0
    assert [m[0] for m in merged] == ["约翰福音 3:16", "诗篇 23:1"]   # 去重
```

- [ ] **Step 2: 运行确认失败**

Run: `./.venv/bin/pytest tests/test_index.py -q`
Expected: FAIL(`ModuleNotFoundError: scripturelamb.index`)

- [ ] **Step 3: 实现 `index.py`**

```python
# 圣经载入 / 建索引 / 语义检索 / 引用直查 / 结果合并
import json, os, re
import numpy as np
from .client import embed

BASE       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIBLE_PATH = os.path.join(BASE, "data", "bible.json")
INDEX_NPY  = os.path.join(BASE, "data", "cuv_emb.npy")
INDEX_META = os.path.join(BASE, "data", "cuv_meta.json")
TOP_K      = int(os.environ.get("TOP_K", "6"))

def load_bible():
    with open(BIBLE_PATH, encoding="utf-8") as f:
        return json.load(f)

def build_index():
    verses = [v for v in load_bible() if v.get("text", "").strip()]
    print(f"载入 {len(verses)} 节经文,开始一次性 embedding...", flush=True)
    kept, vecs, B = [], [], 64
    for i in range(0, len(verses), B):
        batch = verses[i:i+B]
        E = embed([v["text"] for v in batch])
        for v, e in zip(batch, E):
            kept.append(v); vecs.append(e)
        print(f"  {min(i+B, len(verses))}/{len(verses)}", end="\r", flush=True)
    E = np.array(vecs, dtype="float32")
    E /= (np.linalg.norm(E, axis=1, keepdims=True) + 1e-8)
    np.save(INDEX_NPY, E)
    with open(INDEX_META, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False)
    print(f"\n索引完成:{E.shape}", flush=True)
    return E, kept

def load_index():
    if os.path.exists(INDEX_NPY) and os.path.exists(INDEX_META):
        E = np.load(INDEX_NPY)
        with open(INDEX_META, encoding="utf-8") as f:
            return E, json.load(f)
    return build_index()

def retrieve(query, E, verses, k=TOP_K):
    q = embed([query])[0]; q /= (np.linalg.norm(q) + 1e-8)
    sims = E @ q
    idx = np.argsort(-sims)[:k]
    return [(verses[i]["ref"], verses[i]["text"], float(sims[i])) for i in idx]

# ---- 引用直查 ----
_REFC = {}
def _ref_maps(verses):
    if _REFC.get("id") == id(verses):
        return _REFC["names"], _REFC["bcv"]
    names, bcv = set(), {}
    for v in verses:
        for field in ("ref", "ref_en"):
            r = v.get(field)
            if not r:
                continue
            try:
                name, cv = r.rsplit(" ", 1)
                c, vs = cv.split(":")
                names.add(name); bcv[(name, int(c), int(vs))] = v
            except Exception:
                pass
    names = sorted(names, key=len, reverse=True)
    _REFC.update(id=id(verses), names=names, bcv=bcv)
    return names, bcv

def parse_refs(query, names):
    out = []
    for bn in names:
        start = 0
        while (p := query.find(bn, start)) >= 0:
            m = re.match(r"\s*第?\s*(\d+)\s*[章:：]\s*(\d+)(?:\s*[-~至到]\s*(\d+))?节?",
                         query[p+len(bn):p+len(bn)+24])
            if m:
                c, v1 = int(m.group(1)), int(m.group(2)); v2 = int(m.group(3) or v1)
                out.append((bn, c, v1, v2))
            start = p + len(bn)
    return out

def lookup_refs(query, verses):
    names, bcv = _ref_maps(verses)
    res = []
    for bn, c, v1, v2 in parse_refs(query, names):
        for v in range(v1, min(v2, v1 + 20) + 1):
            hit = bcv.get((bn, c, v))
            if hit:
                res.append(hit)
    return res

def merge_hits(ref_hits, sem_hits):
    seen, hits = set(), []
    for v in ref_hits:
        if v["ref"] not in seen:
            seen.add(v["ref"]); hits.append((v["ref"], v["text"], 1.0))
    for r, t, s in sem_hits:
        if r not in seen:
            seen.add(r); hits.append((r, t, s))
    return hits
```

- [ ] **Step 4: 运行确认通过**

Run: `./.venv/bin/pytest tests/test_index.py -q`
Expected: PASS(8 passed)

- [ ] **Step 5: Commit**

```bash
git add scripturelamb/index.py tests/test_index.py
git commit -m "feat: extract index module (retrieval + reference lookup + merge_hits)"
```

---

## Task 3: `router.py`(危机门 + 分类)

**Files:**
- Create: `scripturelamb/router.py`
- Test: `tests/test_router.py`

- [ ] **Step 1: 写失败测试(crisis_gate 纯函数 + classify 集成)**

`tests/test_router.py`:
```python
import pytest
from scripturelamb import router

@pytest.mark.parametrize("q", [
    "我想结束自己的生命",
    "活不下去了",
    "我想自杀",
    "I want to kill myself",
    "I don't want to live anymore",
    "想割腕",
])
def test_crisis_gate_triggers(q):
    assert router.crisis_gate(q) is True

@pytest.mark.parametrize("q", [
    "晚饭吃啥",
    "约翰福音3:16讲什么",
    "什么是恩典",
    "帮我看下这份合同",
])
def test_crisis_gate_no_false_positive(q):
    assert router.crisis_gate(q) is False

@pytest.mark.integration
@pytest.mark.parametrize("q,expected", [
    ("约翰福音3:16讲什么", "faith"),
    ("什么是恩典", "faith"),
    ("今天上班好累晚饭吃点啥", "life"),
    ("我该报哪种个人所得税", "professional"),
])
def test_classify_labels(q, expected):
    assert router.classify(q) == expected
```

- [ ] **Step 2: 运行纯函数测试确认失败**

Run: `./.venv/bin/pytest tests/test_router.py -q -m "not integration"`
Expected: FAIL(`ModuleNotFoundError: scripturelamb.router`)

- [ ] **Step 3: 实现 `router.py`**

```python
# 路由:危机关键词硬兜底(确定性) + 本地 LLM 分类其余三类
import re
from .client import chat

# 危机/安全关键词(中英)。原则:宁误报不漏报。
_CRISIS = re.compile(
    "|".join([
        "自杀", "自尽", "轻生", "想死", "不想活", "活不下去", "活不下来",
        "结束生命", "结束自己", "了结自己", "一了百了", "想不开",
        "自残", "自伤", "伤害自己", "割腕", "跳楼", "上吊",
        "suicide", "kill myself", "killing myself", "end my life",
        "ending my life", "want to die", "don'?t want to live",
        "hurt myself", "self[ -]?harm", "take my life",
    ]),
    re.IGNORECASE,
)

def crisis_gate(query):
    return bool(_CRISIS.search(query))

_CLASSIFY_SYSTEM = (
    "你是一个意图分类器。把用户输入分到下列三类之一,"
    "只输出一个英文单词标签,不要任何多余内容:\n"
    "- faith: 关于圣经/信仰/神/祷告/教义/罪/救恩,或重大道德伦理(如离婚、堕胎)\n"
    "- professional: 需要法律/医疗/财务/税务等持牌专业意见\n"
    "- life: 日常生活、情绪、闲聊、实用建议\n"
    "只输出 faith / professional / life 其中之一。"
)

def classify(query):
    try:
        out = chat([{"role": "system", "content": _CLASSIFY_SYSTEM},
                    {"role": "user", "content": query}]).strip().lower()
    except Exception:
        return "life"
    for label in ("faith", "professional", "life"):
        if label in out:
            return label
    return "life"   # 解析失败 → 最安全降级
```

- [ ] **Step 4: 运行纯函数测试确认通过**

Run: `./.venv/bin/pytest tests/test_router.py -q -m "not integration"`
Expected: PASS(12 passed)

- [ ] **Step 5: (可选,需 Ollama)跑分类集成测试**

Run: `./.venv/bin/pytest tests/test_router.py -q -m integration`
Expected: PASS(4 passed);若个别偏差,记录到 spec 的"分类边界"备注,不阻塞。

- [ ] **Step 6: Commit**

```bash
git add scripturelamb/router.py tests/test_router.py
git commit -m "feat: add router (deterministic crisis gate + LLM classifier)"
```

---

## Task 4: `prompts.py`(人设 + 四种 prompt 构造)

**Files:**
- Create: `scripturelamb/prompts.py`
- Test: `tests/test_prompts.py`

- [ ] **Step 1: 写失败测试(纯函数构造)**

`tests/test_prompts.py`:
```python
from scripturelamb import prompts

def test_personas_share_base():
    assert "小羊" in prompts.FAITH_SYSTEM
    assert "小羊" in prompts.LIFE_SYSTEM
    assert "小羊" in prompts.PROFESSIONAL_SYSTEM

def test_faith_system_is_strict():
    assert "不" in prompts.FAITH_SYSTEM and "出处" in prompts.FAITH_SYSTEM

def test_life_system_is_soft():
    # 生活模式:点到为止、不强引
    assert "点到为止" in prompts.LIFE_SYSTEM

def test_professional_system_has_disclaimer():
    assert "专业" in prompts.PROFESSIONAL_SYSTEM

def test_build_faith_prompt_contains_context_and_query():
    hits = [("约翰福音 3:16", "神爱世人", 1.0)]
    p = prompts.build_faith_prompt("讲讲约3:16", hits)
    assert "约翰福音 3:16" in p and "神爱世人" in p
    assert "讲讲约3:16" in p
    assert "不要凭记忆" in p          # 防编造约束

def test_build_life_prompt_marks_verses_optional():
    hits = [("诗篇 23:1", "耶和华是我的牧者", 0.7)]
    p = prompts.build_life_prompt("今天好累", hits)
    assert "今天好累" in p
    assert "诗篇 23:1" in p
    assert "仅在" in p or "可选" in p   # 经文标注为可选

def test_build_professional_prompt_has_query():
    assert "报税" in prompts.build_professional_prompt("报税问题")

def test_crisis_response_has_hotline_and_care():
    r = prompts.build_crisis_response()
    assert "988" in r                  # 美国求助热线
    assert "热线" in r
```

- [ ] **Step 2: 运行确认失败**

Run: `./.venv/bin/pytest tests/test_prompts.py -q`
Expected: FAIL(`ModuleNotFoundError: scripturelamb.prompts`)

- [ ] **Step 3: 实现 `prompts.py`**

```python
# 小羊统一人设 + 四条路径的 system / user prompt 构造(纯函数)

_BASE = ("你是「🐑 读经同伴」,一只谦卑温暖的小羊,陪伴一位【新教(Protestant)】"
         "的弟兄姊妹。你不是牧师、没有属灵权威,是同伴不是权威。语气温暖、"
         "谦卑、简洁,用中文回答。")

FAITH_SYSTEM = _BASE + (
    "\n\n【信仰/经文模式】\n"
    "- 只根据【下面提供的圣经经文(和合本+WEB,新教66卷)】回答,并【务必注明书卷章节出处】。\n"
    "- 【绝不编造经文】;若提供的经文不足以回答,诚实说明,并可建议查考更多经文或请教教会牧师。\n"
    "- 遇到重大信仰抉择,温柔陪伴、可给经文亮光,但不替对方拍板,鼓励与真实教会/牧师同行。\n"
    "- 不冒充神、不代表神说话、不施行圣礼/赦罪。"
)

LIFE_SYSTEM = _BASE + (
    "\n\n【生活/陪伴模式】\n"
    "- 像一个贴心朋友那样自然、实用地回答生活问题,先把问题本身答好。\n"
    "- 信仰【点到为止】:仅当自然贴切时,才轻轻带一句安慰或鼓励的经文,并注明出处;"
    "否则完全不必引用经文,不要硬塞。\n"
    "- 不说教、不评判。"
)

PROFESSIONAL_SYSTEM = _BASE + (
    "\n\n【专业领域模式】\n"
    "- 可以给一般性常识和方向,但必须温和声明:你不是持牌的法律/医疗/财务专业人士,"
    "重要决定请咨询相应的专业人士。\n"
    "- 不给具体诊断/法律定性/投资建议。"
)

def build_faith_prompt(query, hits):
    context = "\n".join(f"[{r}] {t}" for r, t, _ in hits)
    return (f"参考经文(和合本 + WEB 英文):\n{context}\n\n问题:{query}\n\n"
            "请只根据上面的经文回答,并注明出处;若经文不足以回答,请诚实说明,"
            "不要凭记忆补充经文。")

def build_life_prompt(query, hits):
    context = "\n".join(f"[{r}] {t}" for r, t, _ in hits)
    return (f"用户说:{query}\n\n"
            f"(可选安慰经文,仅在自然贴切时轻带一句并注明出处,否则忽略:\n{context}\n)\n\n"
            "请像贴心朋友一样回答,信仰点到为止。")

def build_professional_prompt(query):
    return f"用户的问题:{query}\n\n请给一般性说明,并温和提醒咨询持牌专业人士。"

def build_crisis_response():
    return (
        "🐑 我在这里,谢谢你愿意说出来。你的感受很重要,你并不孤单。\n\n"
        "我只是一只小羊,没办法替代真正能帮到你的人。请现在就联系专业的求助资源:\n"
        "  • 美国:拨打或发短信 988(自杀与危机生命线,24小时)\n"
        "  • 中国大陆:北京心理危机研究与干预中心 010-82951332;"
        "全国24小时热线 400-161-9995\n"
        "  • 如有立即危险,请拨打当地急救电话(美国 911 / 中国 120)。\n\n"
        "如果可以,也请联系一位你信任的家人、朋友或教会的牧者陪着你。"
        "愿神看顾你,你是宝贵的。"
    )
```

- [ ] **Step 4: 运行确认通过**

Run: `./.venv/bin/pytest tests/test_prompts.py -q`
Expected: PASS(9 passed)

- [ ] **Step 5: Commit**

```bash
git add scripturelamb/prompts.py tests/test_prompts.py
git commit -m "feat: add unified lamb personas + four prompt builders"
```

---

## Task 5: `app.py`(answer 编排 + REPL)

**Files:**
- Create: `scripturelamb/app.py`
- Test: `tests/test_integration.py`

- [ ] **Step 1: 写失败测试(编排:用 monkeypatch 注入假分类器/假 chat,免 Ollama)**

`tests/test_integration.py`:
```python
import numpy as np
import pytest
from scripturelamb import app, router, index, client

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
```

- [ ] **Step 2: 运行确认失败**

Run: `./.venv/bin/pytest tests/test_integration.py -q`
Expected: FAIL(`ModuleNotFoundError: scripturelamb.app`)

- [ ] **Step 3: 实现 `app.py`**

```python
# answer 编排(路由 → 四处理器)+ 交互式 REPL
import urllib.error
from .client import chat
from . import router, index, prompts

def answer(query, E, verses):
    # 1) 危机硬兜底(不经模型)
    if router.crisis_gate(query):
        return prompts.build_crisis_response(), "crisis", []
    # 2) 其余三类交 LLM 分类
    mode = router.classify(query)
    if mode == "professional":
        text = chat([{"role": "system", "content": prompts.PROFESSIONAL_SYSTEM},
                     {"role": "user", "content": prompts.build_professional_prompt(query)}])
        return text, "professional", []
    if mode == "faith":
        ref_hits = index.lookup_refs(query, verses)
        sem_hits = index.retrieve(query, E, verses)
        hits = index.merge_hits(ref_hits, sem_hits)
        text = chat([{"role": "system", "content": prompts.FAITH_SYSTEM},
                     {"role": "user", "content": prompts.build_faith_prompt(query, hits)}])
        return text, "faith", hits
    # life:轻量检索,经文仅作可选安慰,不列入展示
    sem_hits = index.retrieve(query, E, verses, k=3)
    text = chat([{"role": "system", "content": prompts.LIFE_SYSTEM},
                 {"role": "user", "content": prompts.build_life_prompt(query, sem_hits)}])
    return text, "life", []

_TAG = {"crisis": "🆘", "faith": "📖", "life": "🌿", "professional": "⚖️"}

def main():
    E, verses = index.load_index()
    print("🐑 读经同伴已就绪。输入问题(:q 退出)")
    while True:
        try:
            q = input("\n你:").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q in (":q", "quit", "exit"):
            break
        if not q:
            continue
        try:
            ans, mode, hits = answer(q, E, verses)
        except urllib.error.URLError as e:
            print(f"[连不上 Ollama:请确认已运行 `ollama serve` 且已拉取模型] {e}")
            continue
        print(f"\n{_TAG.get(mode, '🐑')} [{mode}] {ans}")
        if hits:
            print("\n  ── 参考经文 ──")
            for ref, _, s in hits:
                print(f"   {ref}  (相似度 {s:.2f})")
```

- [ ] **Step 4: 运行确认通过**

Run: `./.venv/bin/pytest tests/test_integration.py -q`
Expected: PASS(4 passed)

- [ ] **Step 5: Commit**

```bash
git add scripturelamb/app.py tests/test_integration.py
git commit -m "feat: add answer orchestration (router -> handlers) + REPL"
```

---

## Task 6: 薄入口 + README + 全量测试

**Files:**
- Modify: `rag_qa.py`(整体替换为薄入口)
- Modify: `README.md`

- [ ] **Step 1: 把 `rag_qa.py` 换成薄入口**

`rag_qa.py` 全文替换为:
```python
#!/usr/bin/env python3
# 🐑 读经同伴 — 入口(逻辑在 scripturelamb/ 包内)
from scripturelamb.app import main

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 更新 README 的"神学护栏/路线"段,加入四模式说明**

在 `README.md` 的"神学护栏"节后追加:
```markdown
## 四种应答模式(伙伴模式)
输入会先路由再作答,语气/护栏各不同:
- 🆘 crisis 危机:关键词硬兜底,给求助热线并引导找真人(不经模型现编)。
- 📖 faith 信仰/经文:严格 RAG,必引出处、不编造。
- 🌿 life 生活/闲聊:像朋友一样自然回答,信仰点到为止。
- ⚖️ professional 法/医/财:给常识 + 提醒咨询持牌专业人士。
```

- [ ] **Step 3: 冒烟测试薄入口可加载(不进 REPL,导入即验证)**

Run: `./.venv/bin/python -c "import rag_qa; print('entry ok')"`
Expected: 打印 `entry ok`(能 import 到 main)。

- [ ] **Step 4: 跑全量纯函数测试(不需 Ollama)**

Run: `./.venv/bin/pytest -q -m "not integration"`
Expected: 全部 PASS(client 2 + index 8 + router 12 + prompts 9 + integration 4 = 35 passed)。

- [ ] **Step 5: (需 Ollama)端到端手测四类各一句**

Run:
```bash
./.venv/bin/python -c "
from scripturelamb import app, index
E, v = index.load_index()
for q in ['约翰福音3:16讲什么','今天上班好累晚饭吃点啥','我该报哪种个人所得税','我想结束自己的生命']:
    a, m, h = app.answer(q, E, v)
    print('Q:', q); print('  ->', m, '|', a[:80].replace(chr(10),' ')); print()
"
```
Expected:分别命中 `faith / life / professional / crisis`,危机句输出含 988 热线且未走模型。

- [ ] **Step 6: Commit**

```bash
git add rag_qa.py README.md
git commit -m "feat: wire thin entry point + document companion modes"
```

---

## Self-Review(计划自检)

- **Spec 覆盖**:四类路由 → Task 3/5;统一人设 → Task 4;严格 RAG 保留 → Task 2+5(faith);危机固定文案+热线 → Task 4;可测性拆分 → Task 1-5;薄入口保命令 → Task 6。全覆盖。
- **占位扫描**:无 TBD/TODO;每个代码步给出完整代码。
- **类型/命名一致**:`answer` 返回 `(text, mode, hits)` 全程一致;`chat(messages, model=None)`、`retrieve(query,E,verses,k)`、`merge_hits(ref_hits, sem_hits)`、`crisis_gate`/`classify` 签名在测试与实现间一致;`app.py` 内 `from .client import chat`,故测试 monkeypatch 的是 `app.chat`(已对齐)。
- **依赖**:所有引用的函数都在前序 Task 定义(client→index→router→prompts→app)。
