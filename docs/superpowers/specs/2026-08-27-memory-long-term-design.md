# M2b 长期记忆(跨会话)· 设计

- 日期:2026-08-27 · 状态:待评审
- 对应架构:`docs/ARCHITECTURE.md` L5(记忆)· 承接 M2a 的 `Context` 接缝

## 背景与目标

M2a 给了**短期**记忆(本次对话缓冲)。但:①关掉重开就忘了你;②7b 会给"名字寓意"等**编造**(prompt 护栏压不住)。

M2b 目标:**跨会话的长期记忆** —— 把用户**真正说过的事实**抽取、持久化,之后每轮**检索相关记忆注入**,做到:
1. **跨会话记得你**(重启后仍知道"你叫张语孟、'语'取自《论语》、'孟'取自《孟子》")。
2. **根治编造**:模型面前摆着"你亲口说的事实",而非靠自己臆测。

**关键洞察**:用**检索(RAG)**而非"大上下文"——不需要 1M 窗口,复用已有 bge-m3 向量机制。

## 范围

**做**:
1. **MemoryStore**:持久化事实条目(文本 + bge-m3 向量),`add(text)` / `retrieve(query,k)`(brute-force 余弦,单用户量小够用);进程启动从磁盘加载,新增即存盘。
2. **抽取 extract_facts(user_text, answer)**:用一次小 LLM 调用,抽出"关于用户、值得长期记住"的事实(只抽**用户真正说过的**,不臆测);无则空。
3. **注入**:每轮先 `retrieve(user 这句话)` 取 top-k 记忆,拼进 system 提示("关于对方你已知道:…")。
4. **接线**:`Context` 持 `MemoryStore` 句柄;orchestrator 答前检索、答后抽取入库;`server` 建一个 store(单用户,跨连接共享、磁盘持久)。
5. **num_ctx 配置**:client 显式设 `num_ctx`(env `OLLAMA_NUM_CTX`,默认 8192),避免注入的记忆/历史在 4096 处被静默截断。

**不做(留后续)**:遗忘/冲突消解、隐私过滤、"小羊自己的记忆"(先只做"用户记忆")、按 token 精确预算。

## 分层(遵循架构 · 不动身体/协议)

- `MemoryStore`、`extract_facts` 属**大脑 L5**,放 `scripturelamb/brain/memory.py`(复用 `client.embed` + numpy)。
- `Context` 加一个 `memory` 字段(向后兼容:None 则退化为纯短期)。
- `app.answer(..., memories=None)`:认知层接收"已知事实"并注入 system。**身体层/协议层完全不动。**

## 数据流(一轮)
```
user 这句 → memory.retrieve(user句) 取相关事实
  → answer(query, history=会话, memories=事实) → 回答
  → memory 中 add( extract_facts(user句, 回答) )   # 把新事实存下(下次/下会话可用)
```

## 持久化
- 文件:`data/memory/facts.jsonl`(每行一条:`{"text":...}`)+ `data/memory/emb.npy`(对应向量)。
- 启动加载;`add` 时 embed 新条目、追加、存盘。data/ 已 gitignore(与向量索引一致,不入库)。

## 防编造闭环(直接解决 张语孟)
- 抽取 prompt 明确:**只抽用户明确陈述的事实**(如"名字张语孟;'语'取自《论语》;'孟'取自《孟子》"),不抽模型自己的解读。
- 检索注入后,system 里就有这条事实 → 再问"寓意"时模型据此回答,而非编"孟=长/善"。

## 测试策略(TDD)
- **MemoryStore(embed 打桩,纯逻辑)**:add 后 retrieve 命中;top-k 排序;空库返回 [];存盘→重载后仍在(跨会话持久)。
- **extract_facts(monkeypatch chat)**:解析 LLM 输出为事实列表;空/无事实→[]。
- **answer(memories=)(monkeypatch chat 抓 messages)**:memories 注入 system;None 时不变(向后兼容)。
- **orchestrator(monkeypatch)**:答前调 retrieve、答后调 add;memories 传进 answer。
- **client num_ctx**:options 带 num_ctx(env 可调)。
- **真机(集成)**:关键验收——第1会话说"张语孟/论语/孟子",**新开一个会话**问"我叫什么、寓意是什么",应答出正确、不编造。

## 交付
特性分支 + TDD 分步提交 + 合并。完成后 `Context` 上短期+长期齐备,人格延续(M6)可再挂 persona。
