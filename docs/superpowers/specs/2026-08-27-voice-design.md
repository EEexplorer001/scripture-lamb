# M5 语音(听 + 说)· 设计

- 日期:2026-08-27 · 状态:待评审
- 架构:`docs/ARCHITECTURE.md` L2(感知/STT)+ 身体播放;承接 M1 已搭的 `stt.py`/`tts.py` 桩 + 音频协议

## 关键决策(de-risk 后)

**全程命令行工具(subprocess),不引任何 Python 音频库** → 绕开 py3.14 兼容风险(实测本机 sounddevice/pyaudio/portaudio 均未装且有风险)。本机已确认可用:`say`✅ `afplay`✅;`whisper-cpp` brew 可装✅。

## 拆成两步

### M5a 说(TTS 播放)——零安装,先做
- **合成**:大脑 `tts` 加 macOS `say` 后端(`say -o file.wav --data-format=LEI16@16000 -v <voice> "文本"`),返回 wav 字节;`piper` 后端保留给 Linux/树莓派。voice 用 env `SAY_VOICE`(默认试中文声 `Tingting`,失败回退默认声)。
- **下发**:回答/主动的 `say.audio` 已是 base64 wav(编排已做)。
- **播放**:`mock_body` 收到 `say.audio` → 写临时 wav → `afplay` 播放(客户端,零安装)。
- **效果**:它会**真的出声说话**(Mac 上直接听到)。

### M5b 听(STT 麦克风)——需安装,单独一步(装前征得同意)
- **安装**:`brew install whisper-cpp`(得 `whisper-cli`)+ 录音工具(`brew install sox`,`sox -d` 录音)+ 一个 whisper ggml 中文可用模型(如 `ggml-base`/`ggml-small`),设 `WHISPER_MODEL`。
- **录音**:`mock_body` 用 `sox -d` 录一段 → 作为 `audio` 消息上传(协议已有)。
- **转写**:大脑 `stt.transcribe` 调 `whisper-cli`(M1 已写,补模型即通)。
- **触发**:先用"按回车开始/停止录音"的按键式(push-to-talk),VAD/唤醒词留身体端(Pi)后续。

## 分层

- TTS/STT 合成转写 = **大脑**(subprocess 调 CLI/二进制);
- 录音采集 + 播放 = **身体端(现在是 mock_body)**;真身体(Pi)将来用自己的麦/喇叭。
- 协议消息格式不变(`audio` 上行 / `say.audio` 下行)。

## 依赖策略(延续极简)
- 说:`say`/`afplay`(系统自带,零依赖)。
- 听:`whisper-cli`/`sox`(brew 二进制)+ 模型文件(运行时资源,不入库,类比向量索引)。
- **不引 Python 音频库**。

## 测试策略(TDD)
- **tts `say` 后端(subprocess 打桩)**:构造正确的 `say` 命令;`available()` 反映 `say` 是否存在;缺失/失败降级(不带 audio)。
- **mock_body 播放**:抽出"audio→写文件→afplay"为可测函数(afplay 调用打桩,断言写了文件、调了 afplay)。
- **stt `whisper-cli`**(M5b):命令构造 + 缺失降级(M1 已覆盖大部分)。
- **真机**:M5a 让它出声说一句;M5b 对着麦说话→它听懂→回答。

## 交付
M5a 特性分支 + TDD + 真机出声演示 → 合并。M5b 装前先征得同意,再同样流程。
