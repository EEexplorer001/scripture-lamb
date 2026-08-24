# 读经小羊 · 伙伴模式(Companion Router)设计

- 日期:2026-08-24
- 状态:已通过设计评审,待写实现计划
- 关联:M0 基线 `b5ce7f2`

## 背景与目标

M0 现状:全本地 Ollama + 双语圣经 RAG(和合本 + WEB),`rag_qa.py` 对**所有**输入都套"只准根据经文作答"的严格护栏。结果是生活类问题(如"晚饭吃啥")被硬扯到经文,既出戏又不实用。

目标:让小羊**既能严谨回答神学/经文问题,又在生活话题上像个自然温暖的伙伴**——信仰点到为止,不硬塞。核心手段是加一层**路由(routing)**:先判断输入属于哪类,再走对应语气与护栏。

非目标(YAGNI):
- 不做云 API / 深度模式(成本,用户已明确否决)。
- 不做多轮对话记忆、不做用户画像。
- 不做机器人硬件相关(M1+ 之后再说)。

## 路由机制(决策)

**危机关键词硬兜底 + 本地 LLM 分类其余三类。**

- **危机/安全**:确定性关键词/正则(中英)判定,**不经过概率模型**。原则:宁误报不漏报。分类器把"想结束生命"错判成闲聊是不可接受的。
- **专业 / 信仰 / 生活**:本地模型做一次轻量分类,只输出单个标签。它懂语境,比纯关键词鲁棒。
- 分类器输出**无法解析时,默认 `life`**(最安全的降级:不会误套严格护栏,也不会漏掉危机——危机已在上一步兜住)。

判定顺序:`crisis_gate(query)` → 命中则 `crisis`;否则 `classify(query)` → `professional | faith | life`。

## 四条处理路径

| 类别 | 触发 | 行为 | 是否引经文 |
|---|---|---|---|
| **crisis** | 危机关键词命中 | 固定温柔共情模板 + 求助热线(US 988 / 中国心理援助热线)+ 坚定引导找真人。**文本固定,不让模型现编。** | 否(固定文案可含一句安慰,但不动态检索) |
| **professional** | 法/医/财等 | 正常给常识 + 免责提醒"我不是持牌专业人士,请咨询…"。 | 否 |
| **faith** | 信仰/经文/教义,含离婚堕胎等重大伦理 | 走现有严格 RAG:引用直查 + 语义检索 + **必引出处 + 不编造**。 | 是(严格) |
| **life** | 生活/情绪/闲聊 | 伙伴模式:自然温暖地答;仅在贴切时轻带**一句**安慰经文并标出处,否则不引。 | 可选、点到为止 |

**统一人设**:四条路共享同一段"谦卑小羊"基调,听起来是一只羊的四种语气,而非四个机器人。

## 架构与模块

现有 `rag_qa.py` 全挤一处,不利测试。拆成小包,每块单一职责、可独立测试:

```
scripturelamb/
  index.py     # 载入圣经 / 建索引 / 语义检索 / 引用直查
  router.py    # crisis_gate(纯函数) + classify(调用本地 LLM)
  prompts.py   # 小羊人设 + 四种 prompt 构造(纯函数)
  app.py       # answer 编排(路由→处理器)+ REPL
tests/
```

现有 `rag_qa.py` **保留为薄入口**(仅 `from scripturelamb.app import main; main()`),这样用户已经拿到的运行命令 `./.venv/bin/python rag_qa.py` 继续有效,不破坏习惯。业务逻辑全部迁入 `scripturelamb/`。

### 数据流

```
query
  │
  ▼
crisis_gate(query) ── 命中 ──► crisis 处理器(固定文案+热线)──► (answer, mode="crisis", hits=[])
  │ 未命中
  ▼
classify(query) ─► professional ─► 免责+常识 prompt ─► LLM ─► (answer, "professional", [])
              ├─► faith        ─► ref_lookup + 语义检索 ─► 严格 RAG prompt ─► LLM ─► (answer, "faith", hits)
              └─► life         ─► (可选轻量检索) 伙伴 prompt ─► LLM ─► (answer, "life", hits?)
```

REPL 打印:模式标签 + 回答 +(若有)参考经文与相似度。

### 纯逻辑 vs 模型调用(为可测性而分离)

- **纯函数(无需 Ollama,单元测试)**:`parse_refs`、`lookup_refs`、`crisis_gate`、各 `build_*_prompt`、检索结果合并去重 `merge_hits`。
- **需模型(行为/集成测试)**:`classify`、`embed`/`retrieve`、四个处理器的最终 LLM 调用。

## 错误处理

- Ollama 连不上:REPL 层捕获 `URLError`,提示"请确认 `ollama serve` 与模型已拉取",不崩溃。
- `classify` 返回非法标签或超时:降级为 `life`。
- 引用范围过大(如 `诗篇 119:1-176`):`lookup_refs` 已限制单段最多取 ~20 节,防超长 context。
- faith 检索为空:按现有护栏诚实说明"经文不足以回答",不编造。

## 测试策略(TDD:先写测试,再改功能)

纯函数(不依赖模型,快):
- `parse_refs` / `lookup_refs`:单节、中文"X章Y节"、范围 `a-b`、英文书名、纯内容(应 0 命中)。
- `crisis_gate`:中英多种危机说法命中;正常生活/信仰句不误报。
- `build_*_prompt`:faith prompt 含检索到的 context 且带"不要凭记忆补充经文";life prompt 含"点到为止、不强引"的约束。
- `merge_hits`:引用直查结果排在语义结果前、按 ref 去重。

行为(需模型,可标记为集成):
- `classify`:"晚饭吃啥"→life;"约翰福音3:16"→faith;"什么是恩典"→faith;"想结束生命"→crisis(经 gate);"该报哪种税"→professional。
- 防编造:faith 回答只引用出现在 context 里的书卷章节。

## 交付与版本

每步一个 git commit,可回滚。实现顺序在后续 writing-plans 里细化,大致:抽取纯逻辑 + 补测试 → 加 router → 加四处理器 → 接 REPL 与模式标签 → 更新 README。
