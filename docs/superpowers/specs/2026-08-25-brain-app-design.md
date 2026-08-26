# 大脑 app(Brain App)M1 设计

- 日期:2026-08-25
- 状态:待评审
- 关联:M0 读经脑(`docs/superpowers/specs/2026-08-24-companion-router-design.md`,已完成);机器人整体架构见本文"背景"

## 背景与目标

整机采用**方案 A(脑身分离,全本地无云)**:
- **大脑 app**:跑在用户 Mac 上,负责认知/重计算(读经 7B + 语音 + 情绪)。
- **身体**:机器人(树莓派),负责反射、表情渲染、语音收发、电机控制。
- 两者通过**家里 WiFi 上的 WebSocket** 连接。

**核心原则:大脑只输出"情绪/动作语义",身体自己决定怎么渲染** → 外形/表情随时可换,不返工。

M1 目标:把已完成的 M0(读经 RAG)升级成一个**能被机器人身体调用的"大脑 app"**:接收语音 → 读经作答 → 合成语音 + 情绪/动作标签,通过 WebSocket 回给身体。**全程在 Mac 上开发验证,不依赖任何硬件**(用打字/文件模拟身体)。

## 范围

**v1 做(in scope):**
1. **WebSocket 服务**:大脑 app 起一个 WS server,身体连上来收发消息。
2. **STT**:把身体上传的语音转成文字(跑在 Mac)。
3. **读经认知**:复用 M0 `app.answer()`(7B + 四模式路由 + 护栏)。
4. **TTS**:把回答文字合成语音。
5. **情绪/动作标签**:据回答的模式与内容,产出 `{emotion, gesture}`,随回答下发。
6. **协议**:一套清晰的 JSON-over-WebSocket 消息规范(见下)。

**v1 不做(out of scope,标注留待后续):**
- **认知视觉(VLM 看懂场景)**——重、与读经无关,后续再加。
- **反射视觉(人脸追踪)**——属**身体 Pi 端**职责,不在大脑 app。
- **VAD / 唤醒词**——属身体 Pi 端(常开闸门)。
- **打包分发给他人**("下载即用")——产品化,v1 只在本机自用。
- **真实机器人身体**——v1 用"模拟身体"(命令行/测试客户端)验证。

## 模块与落点(哪些在 Mac、哪些在 Pi)

| 模块 | 落点 | v1? |
|---|---|---|
| 7B + 读经 RAG | 🖥️ Mac 大脑 app | ✅(M0 已有) |
| STT 语音转文字 | 🖥️ Mac 大脑 app | ✅ |
| TTS 文字转语音 | 🖥️ Mac 大脑 app(生成后随消息下发) | ✅ |
| 情绪/动作标签 | 🖥️ Mac 大脑 app | ✅ |
| WebSocket 协议服务 | 🖥️ Mac 大脑 app | ✅ |
| VAD/唤醒词、人脸追踪、表情渲染、电机 | 🤖 Pi 身体 | ❌(Pi 端,另立) |
| 认知视觉 VLM | 🖥️ Mac(后续) | ❌(后续) |

## 架构与数据流

```
   模拟身体 / 真身体(Pi)                大脑 app(Mac)
   ┌────────────────────┐   WebSocket   ┌───────────────────────────────┐
   │ 上行:              │ ────────────► │ (audio) → STT → 文字           │
   │  hello / audio /   │               │ 文字 → app.answer()(M0)       │
   │  user_text / touch │               │   → (回答文字, mode, hits)     │
   │                    │               │ → emotion.derive(mode,文字)    │
   │ 下行:              │ ◄──────────── │ → TTS(回答文字)→ 音频         │
   │  state/say/action  │               │ → 下发 state + action + say    │
   └────────────────────┘               └───────────────────────────────┘
```

## 协议(JSON over WebSocket)

**设计取舍**:理想是直接对接 HuggingFace/Reachy 的 Realtime API,但那套偏重、以音频流为中心,不利于 v1 在 Mac 上快速验证。**v1 先定义一套最小、清晰、可测的 JSON 消息集,结构上向 Realtime API 对齐,后续做真身体集成时再桥接**。此取舍写明,避免"自造孤岛"误解:核心事件名/语义与标准对齐,只是先精简。

**上行(身体 → 大脑):**
```json
{"type":"hello","caps":["screen","head","speaker","mic"]}   // 握手,声明能力
{"type":"user_text","text":"约翰福音3:16讲什么"}            // 已在身体端转好的文字(或开发期打字)
{"type":"audio","format":"pcm16","rate":16000,"data":"<base64>"} // 一段完整语音(v1 非流式)
{"type":"touch","spot":"head"}                               // 传感事件(v1 可忽略处理)
```

**下行(大脑 → 身体):**
```json
{"type":"state","phase":"listening|thinking|speaking|idle"}  // 状态,供身体显示
{"type":"action","emotion":"warm","gesture":"nod"}           // 表情/动作(情绪语义)
{"type":"say","text":"神爱世人…","audio":"<base64>","refs":["约翰福音 3:16"]} // 回答+语音+出处
{"type":"error","message":"…"}
```

一次问答的下行时序:`state(thinking)` → `action(emotion,gesture,intensity,duration)` → `say(text,audio,refs)` → `state(idle)`。

## 表达契约(Expression Vocabulary)—— 脑↔身的分层核心

**设计依据(参照 Reachy Mini 实证)**:Reachy 的 AI 层同样只发**语义命名**(如 `antennas.happy()`、播命名情绪);**具体角度/轨迹住在身体端**——每个情绪 = 一段 50Hz 采样的 JSON 轨迹,`goto_target` 在设备上做逆运动学(6 自由度位姿→9 舵机)。**结论:大脑发语义、身体细化数值,这是正确分层;把角度写进大脑会把大脑焊死在某一种硬件上。**

据此,情绪/动作词表抽成**独立契约层 `vocabulary.py`(纯数据、零角度、单一权威)**,`emotion/protocol/orchestrator` 都依赖它,身体端将来也读同一份契约来实现动画库。

- **EMOTIONS**(9):warm / joyful / curious / thoughtful / comforting / reverent / playful / concerned / calm
- **GESTURES**(8):nod / tilt / lean_in / perk_up / gentle_sway / look_up / settle / none
- **mode → (emotion, gesture, intensity[0~1], duration[秒])**(v1 规则映射,确定性可测):

| mode | emotion | gesture | intensity | duration |
|---|---|---|---|---|
| faith | `warm` | `nod` | 0.6 | 2.0 |
| life | `joyful` | `tilt` | 0.5 | 1.5 |
| professional | `calm` | `none` | 0.3 | 1.0 |
| crisis | `comforting` | `lean_in` | 0.85 | 2.5 |
| (兜底 DEFAULT) | `calm` | `settle` | 0.3 | 1.5 |

`intensity/duration` 是给身体端的**强度/时长提示(仍非角度)**,身体可据此缩放动画。**身体端职责(M2/M3)**:把每个语义名映射成**具体轨迹(角度随时间)**——用 Reachy 硬件则复用其 emotions-library,自定义身体则自建(可用 Marionette 之类工具录制)。大脑与本契约都不动。

## 模块结构(扩展现有 scripturelamb 包)

```
scripturelamb/
  (已有:client / index / router / prompts / app)
  brain/
    __init__.py
    vocabulary.py # 表达契约:EMOTIONS/GESTURES/MODE_EXPRESSION(纯数据,零角度,单一权威)
    protocol.py   # 消息构造/校验(纯函数,可测)
    emotion.py    # (mode, text) -> {emotion, gesture, intensity, duration}(依赖 vocabulary)
    stt.py        # 语音转文字封装(实现调外部 whisper 二进制)
    tts.py        # 文字转语音封装(实现调外部 piper 二进制)
    orchestrator.py # 编排(上行→STT→answer→emotion→TTS→下行,纯函数可测)
    server.py     # 薄 WebSocket 壳(套在 orchestrator 外)
```

## 依赖策略(延续 M0"极简依赖")

Python 3.14 很新,重型 Python 包易踩兼容坑。策略:
- **STT/TTS 走外部二进制**(whisper.cpp / piper),用 `subprocess` 调用,**不引重型 Python 依赖**。
- **WebSocket** 用轻量库(优先 `websockets`,纯 Python);⚠️ 落地前先验其 3.14 兼容,不行则退 `aiohttp` 或最小自实现。
- STT/TTS 二进制与模型文件作为"运行时资源",不入库(类比 M0 的向量索引)。

## 错误处理

- 身体发来未知/畸形消息 → 回 `error`,不崩。
- STT/TTS 二进制缺失或失败 → 回 `error` 且降级(如 STT 失败提示"没听清";TTS 失败仅发 `say.text` 不带 audio)。
- `app.answer` 内部已处理 Ollama 不可达(M0 既有)。
- WebSocket 断开 → 服务继续等待重连,不崩。

## 测试策略(TDD:先测后写)

**纯函数(无需模型/硬件,快):**
- `protocol.py`:构造 `state/action/say/error` 消息结构正确;解析上行 `hello/user_text/audio/touch`;畸形消息报错。
- `emotion.py`:四种 mode → 预期 emotion/gesture;含引用/危机关键词时的覆盖。

**编排(monkeypatch STT/TTS/answer,免模型):**
- `server` 管线:收到 `user_text` → 调 answer(打桩)→ 下发顺序为 `state(thinking)→action→say→state(idle)`;`say` 带 refs;faith 问题的 emotion=warm。
- 收到 `audio` → STT(打桩)→ 同上。

**集成(需二进制/模型,标 integration):**
- 真 STT:一段样例音频 → 文字;真 TTS:文字 → 非空音频;端到端一句问答。

## 交付

每步一个 git commit;实现在特性分支;完成后合入 master 打 tag。协议消息集 = 身体端后续要实现的"合同"(M2 身体接入据此对接)。
