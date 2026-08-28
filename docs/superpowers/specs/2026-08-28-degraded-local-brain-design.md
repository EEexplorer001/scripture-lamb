# 降级本地脑 · 设计(P4)

> 对着 `docs/ARCHITECTURE.md` §0 原则7 + §3 B-cog + §5 离线降级一轮走。
> 日期:2026-08-28 · 状态:待评审

## 目标(一句话)

连不上主脑(Mac/WiFi 断)时,机器人身体仍**本地初级交流**——念经文、模板问候/安慰、
优雅兜底——**绝不变哑巴**;主脑恢复自动切回。

## 硬约束(架构原则7)

麦克风/扬声器随机身走;7B 跑不进 Pi 是既定约束。故降级脑**不带 LLM**:
靠**经文直查(无需模型)+ 模板 + 兜底**。可选身体侧 tiny LLM(0.5b)明确留后续。

## 三块

### 1. 共享经文核心 `scripturelamb/scripture/core.py`(还解耦债)

把**纯**(不依赖 Ollama)的经文逻辑从 `index.py` 抽出,大脑与身体**共用一份**:
`load_bible / cn_to_int / parse_refs / lookup_refs / _ref_maps / merge_hits`。
- `index.py` 保留 embedding 相关(`build_index/load_index/retrieve/TOP_K`),并**再导出**上述纯函数
  → `app.py`、`test_index.py` 现有 `index.parse_refs` 等**零改动**(向后兼容)。
- 身体降级脑 import `scripture.core`,不碰 `index`(不引 numpy/embed/Ollama)。

### 2. 降级脑 `scripturelamb/body/reflex_brain.py`(纯,可测)

```
LocalReflexBrain(verses).respond(text) -> {"text","refs","emotion"}
```
决策级联:
1. **经文直查**命中(`念约翰3:16`)→ 念出经文原文,`emotion="reverent"`,`refs=[...]`。无需模型。
2. **模板**:简单关键词/问候(你好/在吗/晚安…)→ 对应问候/道晚安模板,`emotion="warm"`。
3. **优雅兜底**:其余 → "我先陪着你,等主脑回来我们细聊" + 可选一节安慰经文,`emotion="comforting"`。

**边界**:降级脑只做上面这些;不假装能答神学/生活难题(那是 7B 的活)。兜底话术**诚实说明**"主脑不在"。

### 3. BrainClient 接缝 + failover `scripturelamb/body/brain_client.py`

- 抽象:身体把用户输入交给"当前脑",拿回 `{text,refs,emotion,audio?}`。
- `RemoteBrain`:现有 WebSocket 到 Mac(主力,带 7B/记忆/TTS)。
- `LocalReflexBrain`:上面的本地脑;本地 TTS 出声(MVP 复用 `brain.tts` 的 `say` 后端,本机离线可用;Pi 侧 espeak/piper 属后续)。
- **失败即降级**:连不上/断线 → 切本地;后台定时重连,恢复 → 切回。切换**打点告知**(mock_body 显 `🔌 离线降级` / `🔗 主脑已恢复`),不静默。

## mock_body 接线

- 连主脑失败/断线 → 进本地模式:`LocalReflexBrain.respond` + 本地 `say` 出声,免提/打字照常。
- 后台重连;成功回主脑模式。
- 免提采集(P3 的 body/listen)在两种模式下都在。

## 不做(YAGNI)

- 身体侧 tiny LLM(0.5b)—— 后续增强。
- Pi 侧 espeak/piper 本地 TTS 后端 —— 后续(接口留好)。
- 降级态下的长期记忆写入 —— 降级只读不写(避免半套记忆漂移);恢复后走主脑正常记。

## 测试

- **重构**:抽核心后 `test_index.py` 全绿(向后兼容验证)。新增 `test_scripture_core.py` 直测 core。
- **降级脑单测**:直查命中念经文;问候关键词走模板;其余走兜底且话术含"主脑不在"语义;**不依赖 Ollama/numpy**(纯)。
- **failover 单测**:注入"连接失败" → 用 LocalReflexBrain;注入"恢复" → 切回 RemoteBrain(切换逻辑可注入可测)。
- **离线 demo(手动/脚本)**:不起大脑,直接问 `约翰3:16` → 本地念出经文;确认不哑巴。

## 验收

- 关掉大脑 server,身体仍能:念出经文直查、回问候、优雅兜底,并**出声**。
- 大脑恢复 → 自动切回,全功能(7B/记忆/世界感知)复原。
- 现有 157 单测 + 9 E2E 全绿不回归;经文核心抽取对 `app`/`index` 透明。
