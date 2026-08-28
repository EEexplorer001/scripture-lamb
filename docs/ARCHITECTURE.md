# 读经陪伴机器人 · 目标架构(Target Architecture)

> 这是**整个项目的单一权威架构**。所有里程碑、spec、实现都对着它走。
> 定位:一个**会记忆、有情绪、会主动、活着**的本地(无云)基督教读经**陪伴者**——
> 不是一个无状态问答机。**陪伴者本质是有状态的**,记忆是地基,不是后加的功能。
>
> 日期:2026-08-26 · 状态:待评审
> 修订 2026-08-28:补入**感知/倾听层**细化(VAD 免提断句、半双工、本地倾听反射)、
> **音频身体↔大脑边界**(麦克风/播放在身体,STT/TTS 在大脑)、**B-cog 降级本地脑**
> (离电脑也能初级交流)、以及 **E2E/回归 harness** 作为交付级验证项。

## 0. 第一性原则(不可动摇)

1. **全本地、无第三方云**(Ollama:qwen2.5:7b + bge-m3)。
2. **脑身分离**:大脑(Mac,有状态)↔ WebSocket 契约 ↔ 身体(树莓派,反射+渲染)。
3. **大脑发语义,身体细化数值**:大脑只出情绪/动作**语义**;角度/轨迹/活气在身体。换外形/换硬件不动大脑。
4. **分层解耦**:每层单一职责、清晰接口、可独立测试与替换;依赖只从上指向下/指向契约。
5. **有状态优先**:会话、记忆、人格延续是**一等公民**,从架构第一天就在(此前遗漏,现补正)。
6. **可分发**:最终必须是**别人能下载即用的本地程序**(见 §9 D 层),不是"只有作者电脑能跑的代码"。
7. **离线不失能(降级而非失声)**:麦克风/扬声器是**机器人身体硬件**,随机身走。连不上主脑(WiFi 断/主机关)时,身体仍**本地保有初级交流**——直查经文、模板问候/安慰、优雅兜底——绝不变成哑巴。7B 跑不进 Pi 是既定约束(见 §3 B-cog),故完整对话仍需主脑在网内可达,同 Reachy Mini 把重脑 offload。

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
      ▲ 音频双向过契约:身体上行 audio(采集) · 大脑下行 say.audio(TTS)
┌──────────────────── 身体(树莓派 · 反射 + 渲染 + 降级脑)──────────────────┐
│  B-cog 降级认知  连不上主脑时的本地初级交流(经文直查+模板+兜底)· BrainClient 接缝 │
│  B3 行为机  idle/listening/thinking/speaking/reacting 状态机(本地驱动转移)   │
│  B2 活气层  idle 呼吸 + 抖动 + 噪声 + 宏观 fidget(防死板)             │
│  B1 渲染层  语义名→具体轨迹角度(屏幕脸表情 / 头部动作 / 逆运动学)· 倾听专注反射本地渲染 │
│  B0 反射层  唤醒词 / VAD 断句 / 麦克风采集 · 扬声器播放 · 半双工静音 / 人脸追踪 / 电机(低延迟)│
└────────────────────────────────────────────────────────────────────────┘
```

> **音频归属(2026-08-28 定)**:麦克风采集、VAD 断句、半双工静音、扬声器播放 **全在身体 B0**(硬件 I/O,随机身走,可移植:Mac 开发 `sox`/`afplay` → Pi `arecord`/`aplay`,仅换后端)。**STT/TTS 在大脑**(L2/L3,重计算,走 WiFi)。**倾听专注反射本地渲染,不等大脑往返**——WiFi 抖动也不看起来像死机。

## 2. 大脑各层(职责 / 接口 / 依赖 / 状态)

| 层 | 职责 | 关键接口 | 依赖 | 现状 |
|---|---|---|---|---|
| **L0 Client** | Ollama HTTP:chat/embed + 配置 | `chat(msgs)` `embed(texts)` | — | ✅ 已建 |
| **L0 Index** | 圣经载入/建索引/语义检索/引用直查 | `retrieve` `lookup_refs` `merge_hits` | Client | ✅ 已建 |
| **L0 Time** | 日期/时段感(给上下文+主动) | `now_context()` | — | ✅ 已建(timectx) |
| **L1 Transport** | WebSocket 薄壳 + 消息协议 | `serve()` `protocol.*` | Orchestrator | ✅ 已建 |
| **L2 Perception** | STT(语音转文字,**音频由身体上行**);VLM 认知视觉(后期) | `stt.transcribe` | Client/二进制 | ✅ STT 已接(whisper.cpp);VLM 未做 |
| **L3 Expression** | mode/内容→情绪/动作语义 + 强度 | `emotion.derive` `vocabulary` | vocabulary | ✅ 已建(强度暂固定,待"按内容调") |
| **L4 Cognition** | 读经 RAG + 四模式路由 + 护栏 + **工具调用(web_search 查任何事)** | `answer(...)` `_chat_with_tools` | Index/Client/prompts/world | ✅ 已建(会话+记忆+时间+WORLD_SENSE 工具调用) |
| **L5 Memory** | 短期会话缓冲 + 长期记忆(用户/小羊分开) | `Context.history` `MemoryStore.retrieve/remember_from/recent` | Client/Index(复用向量) | ✅ 已建(短期 Context + 长期向量库跨会话) |
| **L6 Persona** | 稳定人格 + 跨会话延续 | 注入 system 的人格块(可含记忆摘要) | Memory | 🟡 有静态人格 + 记忆注入,抽象人格块延续待完善 |
| **L7 Initiative** | 基于记忆+时间主动发起 **+ 仲裁**(生成期噤声已建;**倾听期噤声待建**:`listening` 即置 busy,`LISTEN_MAX_S` 看门狗防卡死) | `maybe_initiate()` `SessionState` `tick()` | Memory/Time | 🟡 主动+生成期仲裁 ✅;倾听期抑制 ⬜(感知层里补) |
| **编排 Orchestrator** | 串起 感知→会话+记忆→认知→表达→TTS→下行 | `handle_inbound(msg, E, verses, ctx)` | L2–L7 | ✅ 已建(持 Context 接会话/记忆;`listening` 分支待感知层补) |

## 3. 身体各层

| 层 | 职责 | 现状 |
|---|---|---|
| **B0 反射** | 麦克风采集 · **VAD 断句** · 半双工静音 · 扬声器播放 · 唤醒(后)/人脸追踪/电机实时控制。音频后端可插拔(Mac `sox`/`afplay` → Pi `arecord`/`aplay`) | 🟡 mock_body(Mac)先行,`body/audio` 抽后端 |
| **B1 渲染** | 语义名→具体轨迹角度(逆运动学);**倾听专注反射本地渲染**(不等大脑);**声音身份**(`body/sound.py` 情绪→合成小声音) | 🟡 声音身份 ✅;动作轨迹 ⬜ M6(用 Reachy 复用其库,或自建/Marionette 录) |
| **B2 活气** | idle 呼吸+抖动+噪声+宏观 fidget | ⬜ M6(**防死板的关键,住这里,不在大脑**) |
| **B3 行为机** | 状态机 idle/listening/thinking/speaking/reacting;**本地驱动 idle→listening→(上行)转移**;经 BrainClient 接缝路由到远程/降级脑 | 🟡 感知层里建 |
| **B-cog 降级认知** | 连不上主脑时的**本地初级交流**:①经文直查(parse_refs + 缓存索引,无需 7B)②模板问候/安慰/回执 ③优雅兜底("我先陪着你")。**BrainClient**:`RemoteBrain`(WiFi)/`LocalReflexBrain`(本地),连接监控自动 failover。可选身体侧 tiny LLM(qwen2.5:0.5b)留后续。 | ✅ `body/reflex_brain`+`body/brain_client`(Failover+LocalBrainAdapter);离线 demo 验过(念经文/问候/兜底/本地出声)。共享 `scripture/core` 抽出。Pi 侧本地 TTS(espeak/piper)留后续 |

## 4. 契约(唯一接缝)

- **WebSocket 消息协议**:上行 `hello/user_text/audio/touch/`**`listening`**;下行 `state/action/say/error/heard`。
  - **`listening`**(上行,身体→大脑):人声起始信号。大脑立即 `state.busy=True`(抢占主动)+ 下发 `state("listening")`。**倾听专注反射由身体本地渲染,不靠此往返**;此信号只为**仲裁**(别插用户话)与状态广播。
  - `audio`(上行):VAD 断句后的整段话(隐含倾听结束)→ STT→应答。
  - `state.phase` 增 `"listening"`(`state()` 本就接受任意 phase,零改动)。
  ⚠️ 客户端必须消费 `hello` 应答(已修的错位坑)。
- **表达契约 `vocabulary.py`**:EMOTIONS/GESTURES + `mode→(emotion,gesture,intensity,duration)`,纯数据零角度。
  - 增语义项 **`attentive` 情绪 + `lean_in` 倾听手势** —— 身体据此本地渲染倾听专注反射。
- **共享经文核心 `scripturelamb/scripture/core.py`**(接缝,✅ 已建):parse_refs + 引用直查 + 经文载入的**纯核心**(不依赖 Ollama/numpy),大脑(L4,`index` 再导出)与身体(B-cog 降级直查)**共用一份**,不重复代码。
- **活气责任**:身体端**必须**实现 idle 呼吸/抖动/噪声/宏观 fidget(写入契约作为交付项)。

## 5. 数据流

**被动一轮(用户开口)**:
```
身体 B0 VAD 检测人声起始 → 本地即刻倾听专注反射(B1)+ 上行 listening
  → 大脑 L7 置 busy(噤声主动)+ 下发 state(listening)
身体 B0 VAD 断句 → 上行 audio → L2 STT → L5 取会话窗口+检索长期记忆
  → L4 认知(读经RAG+路由+护栏,带记忆上下文) → L5 更新记忆(抽取新事实)
  → L3 表达(情绪+按内容调强度) → TTS → 下行 state/action/say
  → 身体放 say.audio 期间半双工静音麦克风,放完解静音 → 回 idle
```
**离线降级一轮(连不上主脑)**:
```
身体 B0 VAD → B3 行为机经 BrainClient 发现 RemoteBrain 不可达 → 切 LocalReflexBrain
  → B-cog:经文直查命中则念经文 / 否则模板问候或安慰兜底 → 本地 TTS 出声
  (主脑恢复可达 → 自动切回 RemoteBrain)
```
**主动一轮(小羊开口)**:
```
L7 Initiative(定时/事件)读 L5 记忆 + L0 时间 → 生成主动话题
  → L4 润色 → L3 表达 → 下行 → 身体
```

## 6. 现状 vs 目标:设计债与受控重构点

- ~~**债 1(地基)**:`app.answer` 与 `handle_inbound` 无状态单轮~~ → **已还(M2)**:引入 `Context`(持会话缓冲 + 记忆句柄),`answer` 收 `history/memories/time_ctx`,`handle_inbound` 持 `ctx`;身体/协议层未动,正如原修法所设。
- **债 2**:强度固定 → 表达层加"按内容调强度"(语义级,留大脑)。**仍开**。
- **新债(P4 还)**:经文直查核心尚在 brain 包内,身体降级脑要复用 → 抽出共享 `scripturelamb/scripture/`。
- **缺口**:L6 人格块延续、身体各层(B0-B3+B-cog)—— 均按里程碑补,**接口在本架构里已预留**。

## 7. 里程碑重排(对着本架构走)

| 里程碑 | 内容 | 层 |
|---|---|---|
| M0 ✅ | 读经脑 + 四模式路由 + 护栏 | L4 |
| M1 ✅ | 大脑 app:协议/表达/STT-TTS 框架/WebSocket | L1–L3 |
| M2 ✅ | `Context`:短期会话缓冲 + 长期记忆(复用向量)+ 人格延续 | L5/L6 + 重构接缝 |
| M3 ✅ | Initiative + 时间上下文 + 真·主动仲裁 + 世界感知开关 | L7/L0 |
| M5 ✅ | 真语音:whisper.cpp STT + TTS(edge 神经嗓音/say/piper 可插拔)+ 归一化 | L2/L3 |
| **▶ P1 文档(本轮)** | 更新本架构:感知/倾听边界 + B-cog 降级脑 + E2E 位置(定死分层再动手) | 全局 |
| **P2 E2E 回归基线** | 动手前先给现有全部流程钉真·端到端回归(真 Ollama+WebSocket+音频,断因果链非只判 200) | D 层验证 |
| **P3 感知/倾听层** | VAD 免提断句 + 倾听状态机 + 半双工 + 本地专注反射 + `listening` 仲裁;`body/audio`+`body/listen` | B0/B3 + L1/L3/L7 |
| **P4 降级本地脑** | BrainClient 接缝 + `LocalReflexBrain`(经文直查+模板+兜底)+ 共享 `scripture/` 核心 + 连接 failover | B-cog + 共享核心 |
| M-声音身份 ✅ | `body/sound.py` 程序合成可爱非语言小声音(滑音+FM+颤音,零素材)+ 说话 `VOICE_PITCH` 升调 → 同一小生物;挂主动动作/idle,回复不 blip | B1/B2 + L3 |
| M-世界感知泛化 ✅ | `world.web_search`(工具)+ `app` 工具调用环 + `client.chat_full`;WORLD_SENSE 开则大脑可上网查任何事(Bing keyless 可插拔),大脑本体仍本地;搜索质量不足处可切 keyed API | L4 |
| M4 交付分发 | 打包成**别人能下载即用**的本地程序(见 §9),含首次安装向导 | D 层 |
| M6 身体 | Pi:反射+渲染+活气+行为机,连大脑 | B0–B3 |
| M7 认知视觉 | VLM 看懂场景 | L2 |
| M8 自定义外形 | 壳 + 屏幕脸 | B1 |

> M4 交付与 M5+ 身体**相互独立、可并行**:M4 把"纯软件陪伴者"变成别人能装的产品(先无实体);
> 身体是后续硬件升级。**做完大脑(M2/M3)就该 M4 打包**,否则只是"我电脑上的代码"。

## 9. 交付与分发(Delivery & Distribution)—— D 层

**目标**:非技术用户**下载即用**,且**全程本地无云**。

**形态(已定 · 2026-08-26)**:**本地运行 + Web UI 的桌面程序**为**主力**(Ollama/LM Studio 同款模式)。大脑在用户机器上跑,浏览器/壳窗口只是前端。
理由:省服务器成本与运维、数据最私密、且**契合机器人板载脑终局**——对作者最省事。接受的代价:安装门槛(要装 Ollama + 拉模型),会挡掉一部分非技术用户。
**self-host(自己架 web app)= 同一套代码的另一种部署,技术上可行、不违背"无第三方云"(自己控制),但因引入 GPU 服务器成本 + 个人数据上服务器,不作主力;留作以后"公开 demo / 给装不了的人用"的可选项。**

**D 层组成**:
| 组件 | 职责 |
|---|---|
| **首次安装向导** | 检测/引导安装 Ollama → 拉模型(7b≈4.7G + bge-m3≈1.2G)→ 下载圣经索引(≈130M)。模型太大不能内置,首启动引导拉取(同 Ollama 做法)。 |
| **Web UI(前端)** | 聊天界面 + 小羊的脸/表情。⭐**同一套 Web UI 前端 = 桌面程序界面,也能直接当身体端 B1「屏幕脸」渲染层**(一份前端两处复用)。✅ v1 已建:`web/`(Vector 式 SVG 脸 + 聊天 + 状态)+ `tools/body_server.py`(身体枢纽:复用 body/ + 浏览器 WS + 静态托管);浏览器只显示/输入,音频硬件仍在 Python 身体侧。 |
| **本地后端** | 复用现有大脑 app(WebSocket 服务),UI 通过它对话。 |
| **打包壳** | 把后端+前端+启动逻辑打成一个可下载安装包。 |

**跨平台**:Ollama 本身跨 Mac/Win/Linux;打包壳候选 **Tauri(轻)/ Electron / PyInstaller** —— 到 M4 时再定(⚠️ 这是一个**待决策点**:UI 用 web 前端最省、且能兼当机器人脸)。

**诚实的约束**:①模型下载大(≈6G),首启动慢,需引导;②要跑 7b 需要一台还行的机器(本地路线的固有代价);③自动更新、配置页(改模型/人格)属 D 层后续。

**架构影响**:D 层是**把整个大脑 app 包起来交付**,不新增大脑内部层,也不动脑身契约 —— 所以它**不会打乱架构**,是外面加一层壳。

## 8. 横切关注点

- **本地/隐私**:全部本地;长期记忆含遗忘 + 过滤(什么该记/不该记)。
- **单用户**:桌面宠物=一个用户,记忆无需多用户隔离(简化)。
- **延迟**:启动预热模型;短期记忆省重复;身体反射本地低延迟。
- **测试铁律**:端到端测试**必须逐字复刻真实客户端序列**(含握手/心跳);性能/延迟靠**真机量**不靠打桩单测(踩过坑)。
- **E2E / 回归 harness(交付级验证,P2 建)**:除 142 打桩单测外,建一套**真·端到端**场景(真 Ollama + 真 WebSocket + 真音频),覆盖既有全部流程 —— 主动说话开关、世界感知、记忆召回、TTS 真出声、STT 识别、归一化、以及新增的倾听抑制与离线 failover。**断因果链**(如"倾听期主动确实被抑制""失联后 LocalReflexBrain 确实接管"),非只判连接成功。**动手改任何流程前先跑一遍钉住绿基线**,改完回归。位置 `tests/e2e/`(或 `scripts/e2e_*.py`),需真环境故与单测分开标记。
- **人格双库**:区分"用户记忆"与"小羊自己的记忆"。
