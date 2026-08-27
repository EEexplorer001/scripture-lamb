# M3 主动 + 时间感 · 设计

- 日期:2026-08-27 · 状态:待评审
- 对应架构:`docs/ARCHITECTURE.md` L7(主动)+ L0(时间感)· 承接 M2 的 Context/Memory

## 目标

让小羊**像活物**:①**知道现在几点**(答话能"晚上好"、结合时段);②**会主动开口**——连上时基于"记忆+时间"主动打招呼(如"早,昨天你说累,今天好点没?"),而不是干等你先说。

## 范围

**做**:
1. **时间感 `time.now_context(now=None)`**:纯函数,给"2026年8月27日 周三 晚上"这类字符串(now 可注入 → 可测)。
2. **答话时间感知**:`answer(..., time_ctx=None)` 把时间注入 system,让普通回答也知道时段。
3. **主动打招呼 `initiative.greeting(memories, time_ctx)`**:一次 LLM 调用,用"已知的关于对方的事 + 当前时间"生成一句温暖的主动开场。
4. **连上即主动**:orchestrator 收到 `hello` 时,若已有记忆 → 生成并下发主动问候(身体一连上就先开口);无记忆 → 仍只回 idle。
5. `MemoryStore.recent(n)`:取最近 n 条事实供问候用。
6. `mock_body`:hello 后**读到 idle 为止**(显示主动问候),替代原来"只读一条 ack"。

**不做(留后续)**:静默超时后主动搭话(需服务端每连接计时器循环);节日/日程提醒;"小羊自己的记忆"。

## 分层(不动身体硬件/协议消息格式)

- `time.py`、`initiative.py` 属大脑(L0/L7),放 `scripturelamb/brain/`。
- `answer` 加可选 `time_ctx`(注入 system,向后兼容)。
- 主动问候复用现有下行消息(state/action/say)——**协议消息格式不变**,只是"谁先说话"变了。

## 数据流(连上即主动)
```
身体连上 → hello →(orchestrator)有记忆? 
  是 → greeting(recent记忆, 当前时间) → 下发 state/action/say(问候)/idle → 身体开口
  否 → 只回 idle
之后每轮:answer 带 time_ctx(答话知道时段)
```

## 时间注入格式
- `now_context` 例:`当前:2026年8月27日 周三 晚上`(时段:凌晨/早上/上午/中午/下午/晚上/深夜,按小时分档)。
- 注入 system:"【当前时间】…"(与记忆块并列)。

## 测试策略(TDD)
- **time.now_context(注入固定 now,纯)**:不同小时→不同时段;含年月日周几。
- **initiative.greeting(monkeypatch chat)**:把记忆+时间传进 prompt;返回文本。
- **answer(time_ctx=)(monkeypatch chat 抓 messages)**:time_ctx 注入 system;None 时不变。
- **orchestrator hello**:有记忆→返回含 say(问候)且以 idle 收尾;无记忆→只 [state idle](现有测试保持)。
- **真机**:先存点记忆,新连接应主动问候且结合时间;答话能提到时段。

## 交付
特性分支 + TDD 分步 + 合并。完成后 L0/L7 就位,"活气"里的"主动"这一半有了(身体端的 idle 呼吸/微动作仍属 M5)。
