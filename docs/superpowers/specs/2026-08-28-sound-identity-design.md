# 声音身份 · 设计(M-声音身份)

> 对着 `docs/ARCHITECTURE.md` §3(B1/B2 渲染+活气)+ §4(表达契约)走。
> 日期:2026-08-28 · 状态:待评审

## 目标(一句话)

给小羊一把**自己的嗓子**:①程序合成的可爱非语言小声音(仿 Reachy emotions-library,零素材全本地)
挂到情绪/倾听/idle;②说话声 **+320 升调**,让"说话"和"小声音"是**同一个小生物**(WALL·E 式)。

## 用户已拍板

- 声音来源 = **程序合成**(可爱经原型试听通过:滑音+FM+颤音+软ADSR+中高音区)。
- 统一路线 = **A**:留萌合成音 + 说话升调 **+320**(A1 温和档,试听选定)。
- 音色**不追求字节级一致**(合成 vs 神经TTS 是两套发声器),追求**同一性格**(音区/软度/可爱)。

## 两块

### 1. 合成音库 `scripturelamb/body/sound.py`(身体渲染,读词表契约)

- 合成原语(numpy + wave,纯本地):`tone`(滑音+FM+颤音+软包络)、`seq`、`to_wav`。
- `synth(name) -> wav 字节`:覆盖 `vocabulary.EMOTIONS` 全部 + 状态 `attentive`/`idle`。
  - 已调好:warm/curious/playful/joyful/comforting/attentive/idle;补 thoughtful/reverent/concerned/calm。
- **确定性**(无随机)→ 可测:每情绪产出合法 WAV(RIFF/单声道/16bit/样本>0)、可复现。
- 大脑**零改动**:它本就发语义情绪(`action.emotion`);身体据此 `synth` 出声。

### 2. 说话升调 `scripturelamb/brain/tts.py`(L3 表达,声音字符)

- 新 env `VOICE_PITCH`(cents,默认 `320`;`0`=关)。
- `synthesize` 末尾过 `_pitch()`:sox `pitch <cents>`。副产物:edge 的 mp3 也被转成**升调 WAV**,下游统一 WAV(afplay/aplay 都吃)。
- `_pitch` **防御**:无 sox / 升调=0 / sox 失败 → 原样返回(绝不因升调把声音搞没)。按 magic(RIFF/mp3)选临时后缀让 sox 认。
- ⚠️Pi 可移植:sox 读 mp3 需 `libsox-fmt-mp3`;本地 `say` 出 WAV 无此顾虑。

## 什么时候响小声音(避免机械)

用户嫌过"每句都动作太机械"。故**回复不 blip**(说话的升调嗓音已是它的声),小声音只在**活气时刻**:
- **倾听起始** → attentive"唔?"(配现有 `👂在听` 本地反射)。
- **主动 action**(`origin=="proactive"`,动作档=纯 blip;说话档=blip+升调说话,俏皮)。
- **idle 偶发小 noise** → `idle` blip,**做成旋钮**(`IDLE_SOUND` 默认关/低频,像主动说话那样可关——非人人受得了)。
- **回复 action**(`origin=="reply"`)→ **不 blip**,只有升调说话。

小声音也走**半双工**(播时静音麦,防自听)。

## mock_body 接线

- 收 `action` 且 `origin=="proactive"` → `play_muted(sound.synth(emotion))`。
- 倾听 `on_start` → 打印 `👂` + `play_muted(sound.synth("attentive"))`。
- (可选)后台 idle 循环:久无活动 → 偶发 `sound.synth("idle")`,`IDLE_SOUND` 开关。
- 说话升调由 `tts.synthesize` 自动带,mock_body 不特殊处理。

## 不做(YAGNI)

- 录音素材库 / .ogg —— 程序合成已选。
- 每情绪多变体/随机化 —— 先一情绪一音;丰富度后续。
- 与动作轨迹的精确同步 —— 真身体(B1)的事,mock_body 只出声。

## 测试

- **sound 单测**:每个 `EMOTIONS` + `attentive`/`idle` → 合法 WAV(wave 解析,mono/16bit/非空);`synth` 确定性(两次相等);音长在合理区间。
- **tts 升调单测**:`VOICE_PITCH=0` → 原样;无 sox(打桩 which→None)→ 原样;既有 exact-byte 测设 `VOICE_PITCH=0` 隔离。
- **tts 升调集成**:真 sox 对真 WAV 升调 → 仍合法 WAV 且字节不同。
- **回归**:168 单测 + 9 E2E 全绿;E2E S3(TTS真出声)在升调默认下仍 RIFF 有效。

## 验收

- 放一段升调说话 + 一个 blip,人耳听着**像同一个小生物**(试听确认)。
- 主动/倾听/idle 有可爱小声音;回复不 blip(不机械)。
- 升调可 `VOICE_PITCH=0` 一键关回原声。
