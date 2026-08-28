# 感知 / 倾听层 · 设计(P3)

> 对着 `docs/ARCHITECTURE.md` §1/§3/§4/§5 走(边界、协议、数据流都在那里)。
> 日期:2026-08-28 · 状态:待评审

## 目标(一句话)

免提续听:VAD 自动断句(替代死板 5 秒)+ 倾听状态机 + 半双工 + 本地专注反射 +
`listening` 信号让主动在你说话时**噤声**(闭掉"插你话"的仲裁漏洞)。

## 边界(已定,见架构 §1)

- **身体 B0**:麦克风采集、VAD 断句、半双工静音、扬声器播放。可插拔后端(Mac `sox`/`afplay`)。
- **身体 B1**:倾听专注反射**本地渲染**(不等大脑往返)。
- **大脑 L1/L7**:收 `listening` → 抢占主动 + 广播 `state("listening")`;STT/TTS 不变。

## 拆成两半(独立可测)

### P3a 大脑侧仲裁(纯逻辑,全单测 + 开 E2E S9)

**仲裁模型 —— 粘性倾听 + 死线即看门狗**

`listening` 与 `audio` 是**两条独立 ws 消息**,中间那段"你正在说"必须持续抑制主动。
现有 `busy=True…处理…busy=False` 是**逐消息**的,扛不住这个间隙 → 新增粘性 `listening` 标志:

```
SessionState:  + listening: bool = False
               + listen_deadline: float = 0.0

is_suppressed(state, now) = state.busy
                          or (state.listening and now < state.listen_deadline)
```

- 收 `listening`:`state.listening=True`;`listen_deadline = now + LISTEN_MAX_S`;`last_activity=now`;下发 `state("listening")`。**不**在消息结束清标志。
- 收 `audio`:照常处理(期间 `busy`),处理完 `state.listening=False`(整段话已消费)。
- **看门狗 = 死线本身**:只有起始没有后续 audio(误触/你又不说了)→ 过 `LISTEN_MAX_S` 后 `is_suppressed` 自然转 False,主动不被永久卡死。**无需额外定时器**。
- `proactive.tick` 内两处 `state.busy` 判断改用 `is_suppressed(state, now)`(仲裁前 + 发送前各一次)。

**契约**:`vocabulary` 增 `attentive` 情绪(风格 `lean_in`)—— 身体据此本地渲染倾听反射。
`listening` 上行 / `state("listening")` 下行:`protocol.parse_inbound`/`state()` 本就通吃,零改动,仅新增用法与文档。

**`listening` 归谁处理**:它是传输/仲裁控制信号(非语义问答)→ **server 特判**(设标志 + 发 state),不进 orchestrator。hello/user_text/audio/touch 仍走 orchestrator。

**新增 env**:`LISTEN_MAX_S`(默认 15,单段话上限/看门狗)。

### P3b 身体侧 VAD(真音频,抽纯逻辑测 + 真麦验证)

- `body/audio.py`:采集 + 播放**可插拔后端**。
  - `record_utterance()`:sox `silence 1 0.1 2% 1 1.0 2%` 自动起录/断句,阻塞到一段话完;返回 16k WAV 字节。
  - `play(bytes)`:afplay;返回 → 播完(供半双工解静音)。
  - 命令构造/后端选择抽成纯函数可测;真录音本身不强测。
- `body/listen.py`:倾听循环 + 半双工状态机(纯逻辑可测)。
  - 连续 VAD:起始(轮询临时文件增长,~100-300ms)→ 触发 `on_speech_start`(发 `listening` + 本地反射);断句 → `on_utterance(wav)`(发 `audio`)。
  - 半双工:放 say.audio 期间 `muted=True`,VAD 循环暂停;播完解静音。**纯状态机**(mute/unmute 转移)抽出单测。
  - 精确帧级 VAD(webrtcvad/silero)留 Pi 升级,接口已抽象,换实现不动协议。
- `tools/mock_body.py`:瘦成 `body` 包 + WebSocket 的壳;连续 VAD 免提 + 半双工 + 起始本地反射(先打印 `👂在听`,声音属"声音身份"里程碑);保留打字。**去掉 `/v` 手动录音**——免提已取代它,且双 `sox -d` 会抢麦克风设备。

## 不做(YAGNI,划清)

- 唤醒词(误触靠 VAD+半双工,唤醒词留后续开关)。
- 倾听的"声音"(嗯?小噪声)—— 属"声音身份"里程碑,挂到这些状态上。
- webrtcvad/silero 精确 VAD —— Pi 升级路径。
- B-cog 降级脑 —— P4。

## 测试

- **P3a 单测**:`is_suppressed` 真值表;`listening` 后倾听窗口内 `tick` 不发、过 `LISTEN_MAX_S` 恢复;server 收 `listening` 发 `state("listening")` 且置粘性抑制;`audio` 后清倾听;`vocabulary` 有 `attentive`。
- **P3a E2E**:打开 `e2e_regression.py` 的 **S9**——真栈里发 `listening`、在窗口内确认主动被抑制,发 `audio` 后恢复。
- **P3b 单测**:sox 命令构造、半双工 mute 状态机;真麦录音由人对着说一次确认(录→断句→heard→出声→半双工不自听)。

## 验收

- 主动**说话/动作在"你正在说"时确实被抑制**(E2E S9 断因果,非只判连接)。
- 免提:不按键,说一句 → 自动断句 → 得到回答;半双工不自触发。
- 现有 142 单测 + P2 的 8 E2E **全绿不回归**(P3a 后 S9 转 PASS,共 9)。
