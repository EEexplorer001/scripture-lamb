# 读经陪伴机器人 · 目标架构(Target Architecture)

> 这是**整个项目的单一权威架构**。所有里程碑、spec、实现都对着它走。
> 定位:一个**会记忆、有情绪、会主动、活着**的本地(无云)基督教读经**陪伴者**——
> 不是一个无状态问答机。**陪伴者本质是有状态的**,记忆是地基,不是后加的功能。
>
> 日期:2026-08-26 · 状态:待评审

## 0. 第一性原则(不可动摇)

1. **全本地、无第三方云**(Ollama:qwen2.5:7b + bge-m3)。
2. **脑身分离**:大脑(Mac,有状态)↔ WebSocket 契约 ↔ 身体(树莓派,反射+渲染)。
3. **大脑发语义,身体细化数值**:大脑只出情绪/动作**语义**;角度/轨迹/活气在身体。换外形/换硬件不动大脑。
4. **分层解耦**:每层单一职责、清晰接口、可独立测试与替换;依赖只从上指向下/指向契约。
5. **有状态优先**:会话、记忆、人格延续是**一等公民**,从架构第一天就在(此前遗漏,现补正)。

## 1. 顶层视图

```
┌──────────────────── 大脑 app(Mac · 有状态 · 无云)────────────────────┐
│  L7 主动层 Initiative      基于记忆+时间主动开口                        │
│  L6 人格层 Persona         稳定人格 + 跨会话延续                        │
│  L5 记忆层 Memory          短期(会话缓冲)+ 长期(向量库,extract/update/retrieve) │
│  L4 认知层 Cognition       读经 RAG(M0)+ 四模式路由 + 护栏            │
│  L3 表达层 Expression      情绪/动作语义(契约)+ 按内容调强度          │
│  L2 感知桥 Perception      STT(语音转文字)/(VLM 认知视觉,后期)      │
│  L1 传输层 Transport       WebSocket 服务(薄壳)+ 消息协议            │
│  L0 基础   Client/Index/Time   Ollama 客户端 · 圣经索引 · 时间感        │
└──────────────────────────── WebSocket 契约(唯一接缝)──────────────────┘
┌──────────────────── 身体(树莓派 · 反射 + 渲染)────────────────────────┐
│  B3 行为机  idle/listening/thinking/speaking/reacting 状态机           │
│  B2 活气层  idle 呼吸 + 抖动 + 噪声 + 宏观 fidget(防死板)             │
│  B1 渲染层  语义名→具体轨迹角度(屏幕脸表情 / 头部动作 / 逆运动学)     │
│  B0 反射层  唤醒词 / VAD / 人脸追踪 / 电机·舵机实时控制(低延迟)       │
└────────────────────────────────────────────────────────────────────────┘
```

## 2. 大脑各层(职责 / 接口 / 依赖 / 状态)

| 层 | 职责 | 关键接口 | 依赖 | 现状 |
|---|---|---|---|---|
| **L0 Client** | Ollama HTTP:chat/embed + 配置 | `chat(msgs)` `embed(texts)` | — | ✅ 已建 |
| **L0 Index** | 圣经载入/建索引/语义检索/引用直查 | `retrieve` `lookup_refs` `merge_hits` | Client | ✅ 已建 |
| **L0 Time** | 日期/时段感(给上下文+主动) | `now_context()` | — | ⬜ 待建 |
| **L1 Transport** | WebSocket 薄壳 + 消息协议 | `serve()` `protocol.*` | Orchestrator | ✅ 已建 |
| **L2 Perception** | STT(语音转文字);VLM 认知视觉(后期) | `stt.transcribe` | Client/二进制 | 🟡 STT 框架就位待接;VLM 未做 |
| **L3 Expression** | mode/内容→情绪/动作语义 + 强度 | `emotion.derive` `vocabulary` | vocabulary | ✅ 已建(强度暂固定,待"按内容调") |
| **L4 Cognition** | 读经 RAG + 四模式路由 + 护栏 | `answer(query, ctx)` | Index/Client/prompts | ✅ 已建(**但无状态,是债**) |
| **L5 Memory** | 短期会话缓冲 + 长期记忆(用户/小羊分开) | `session.append/window` `memory.retrieve/update` | Client/Index(复用向量) | ⬜ **待建(地基级)** |
| **L6 Persona** | 稳定人格 + 跨会话延续 | 注入 system 的人格块(可含记忆摘要) | Memory | 🟡 有静态人格,无延续 |
| **L7 Initiative** | 基于记忆+时间主动发起 | `maybe_initiate()` | Memory/Time | ⬜ 待建 |
| **编排 Orchestrator** | 串起 感知→会话+记忆→认知→表达→TTS→下行 | `handle_inbound(msg, ctx)` | L2–L6 | 🟡 已建但无 session/memory 接缝(**受控重构点**) |

## 3. 身体各层

| 层 | 职责 | 现状 |
|---|---|---|
| **B0 反射** | 唤醒/VAD/人脸追踪/电机实时控制 | ⬜ M2 |
| **B1 渲染** | 语义名→具体轨迹角度(逆运动学) | ⬜ M2/M3(用 Reachy 复用其库,或自建/Marionette 录) |
| **B2 活气** | idle 呼吸+抖动+噪声+宏观 fidget | ⬜ M2/M3(**防死板的关键,住这里,不在大脑**) |
| **B3 行为机** | 状态机 idle/listening/thinking/speaking/reacting | ⬜ M2 |

## 4. 契约(唯一接缝)

- **WebSocket 消息协议**:上行 `hello/user_text/audio/touch`;下行 `state/action/say/error`。
  ⚠️ 客户端必须消费 `hello` 应答(已修的错位坑)。
- **表达契约 `vocabulary.py`**:EMOTIONS/GESTURES + `mode→(emotion,gesture,intensity,duration)`,纯数据零角度。
- **活气责任**:身体端**必须**实现 idle 呼吸/抖动/噪声/宏观 fidget(写入契约作为交付项)。

## 5. 数据流

**被动一轮(用户开口)**:
```
身体感知(mic→VAD→上传) → L2 STT → L5 取会话窗口+检索长期记忆
  → L4 认知(读经RAG+路由+护栏,带记忆上下文) → L5 更新记忆(抽取新事实)
  → L3 表达(情绪+按内容调强度) → TTS → 下行 state/action/say → 身体 B1/B2 渲染+活气
```
**主动一轮(小羊开口)**:
```
L7 Initiative(定时/事件)读 L5 记忆 + L0 时间 → 生成主动话题
  → L4 润色 → L3 表达 → 下行 → 身体
```

## 6. 现状 vs 目标:设计债与受控重构点

- **债 1(地基)**:`app.answer(query,E,verses)` 与 `orchestrator.handle_inbound` 是**无状态单轮**。
  **修法(受控,不推倒)**:引入 `Context` 对象(持会话缓冲 + 记忆句柄 + 人格),`answer` 与 `handle_inbound` 改为接收 `ctx`;身体/协议层不动。
- **债 2**:强度固定 → 表达层加"按内容调强度"(语义级,留大脑)。
- **缺口**:L5 记忆、L6 人格延续、L7 主动、L0 时间感、身体各层 —— 均按里程碑补,但**接口在本架构里已预留**。

## 7. 里程碑重排(对着本架构走)

| 里程碑 | 内容 | 层 |
|---|---|---|
| M0 ✅ | 读经脑 + 四模式路由 + 护栏 | L4 |
| M1 ✅ | 大脑 app:协议/表达/STT-TTS 框架/WebSocket | L1–L3 |
| **M2 记忆(下一步)** | 引入 `Context`:短期会话缓冲 + 长期记忆(复用向量)+ 人格延续 | L5/L6 + 重构接缝 |
| M3 主动 + 时间感 | Initiative + 时间上下文 | L7/L0 |
| M4 真语音 | 接 whisper/piper 二进制 | L2 |
| M5 身体 | Pi:反射+渲染+活气+行为机,连大脑 | B0–B3 |
| M6 认知视觉 | VLM 看懂场景 | L2 |
| M7 自定义外形 | 壳 + 屏幕脸 | B1 |

## 8. 横切关注点

- **本地/隐私**:全部本地;长期记忆含遗忘 + 过滤(什么该记/不该记)。
- **单用户**:桌面宠物=一个用户,记忆无需多用户隔离(简化)。
- **延迟**:启动预热模型;短期记忆省重复;身体反射本地低延迟。
- **测试铁律**:端到端测试**必须逐字复刻真实客户端序列**(含握手/心跳);性能/延迟靠**真机量**不靠打桩单测(踩过坑)。
- **人格双库**:区分"用户记忆"与"小羊自己的记忆"。
