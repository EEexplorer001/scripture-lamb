# M2a 短期会话记忆 + Context 接缝 · 设计

- 日期:2026-08-27 · 状态:待评审
- 对应架构:`docs/ARCHITECTURE.md` L5(记忆)+ §6 受控重构点(引入 `Context`)

## 背景与目标

现状:`app.answer(query,E,verses)` 与 `orchestrator.handle_inbound(msg,E,verses)` **无状态单轮**——每句话从零开始,记不住上一句。这是架构里点名的"债 1"。

M2a 目标:引入 **`Context`(会话对象)**,实现**短期会话记忆**——把最近若干轮对话带进 prompt,让多轮连贯("你刚说的那节经文再讲讲"能接上)。**同时把 `Context` 建成长期记忆/人格将来要插的那根梁。**

## 范围

**做(in scope)**:
1. `Context` 对象:滚动对话缓冲(按轮数上限),`add_user/add_assistant/history()`。
2. `app.answer` 加**可选** `history=None` 参数:有则把历史插进 `[system, *history, user]`(向后兼容,老调用不变)。
3. `orchestrator` 每个会话持一个 `Context`:收到 user_text/audio → 追加用户轮 → 带 `history` 调 answer → 追加回复轮。
4. `server` 每个 WebSocket 连接建一个 `Context`(一个连接=一次会话)。

**不做(留 M2b/后续,但接口预留)**:
- 长期持久记忆(向量库、extract→update→retrieve)——插在同一个 `Context` 上。
- 人格跨会话延续、遗忘/隐私过滤、按 token 精确截断(先按轮数)。

## 分层与解耦(遵循架构)

- `Context` 属**大脑 L5**,放 `scripturelamb/brain/context.py`,**纯逻辑、无模型依赖**(可单测)。
- `app.answer` 加 `history`(认知层接收"对话上下文",合理)——**身体层、协议层完全不动**。
- 长期记忆将来作为 `Context` 的一个字段/句柄注入,不改本次接缝。

## 设计细节

**Context**(纯对象):
- 内部:`turns = [{"role":"user"/"assistant","content":...}]`。
- `add_user(text)` / `add_assistant(text)`:追加。
- `history(max_turns=MAX)`:返回最近 `max_turns` 条(默认上限,如 12 条=6 轮),供插入 prompt。
- 上限用**轮数**(确定性、可测);token 级截断留后续。

**answer 改动**(`app.py`):
- 签名 `answer(query, E, verses, history=None)`。
- 四条路径里,**faith/life/professional** 的 `chat(...)` 消息由 `[system, user]` → `[system, *(history or []), user]`。
- **crisis** 不过模型(固定文案),history 无关,不变。
- classify 仍只看当前句(简单、稳定)。

**编排 + 会话**:
- `handle_inbound(msg, E, verses, ctx)` 新增 `ctx` 参数。
- user_text/audio:`ctx.add_user(text)` → `answer(text,E,verses,history=ctx.history())` → `ctx.add_assistant(ans)`。
- `server` 的 handler:每连接 `ctx = Context()`,循环里传入。

## 数据流(多轮)
```
第1轮:add_user("A") → answer(history=[]) → 回复R1 → add_assistant("R1")
第2轮:add_user("B") → answer(history=[user A, assistant R1]) → 回复R2(能引用上文)→ add_assistant("R2")
```

## 错误处理
- history 为空/None → 行为与现状一致(等价单轮),不破坏老路径。
- 超上限 → 只取最近 max_turns,老的丢弃(短期记忆本就有限)。

## 测试策略(TDD)
- **Context(纯,单测)**:add/history 顺序正确;超上限只留最近 N;空历史返回 []。
- **answer 带 history(monkeypatch chat 抓 messages)**:history 被插在 system 与 user 之间、顺序对;history=None 时消息=原来的 [system,user]。
- **orchestrator 多轮(monkeypatch answer 抓 history 入参)**:第2轮传入的 history 含第1轮的 user+assistant;ctx 正确累积。
- 现有 60+ 测试保持绿(向后兼容)。

## 交付
特性分支 + 每步一 commit + TDD;完成合入 master。这根 `Context` 梁立住后,M2b 长期记忆直接挂上去。
