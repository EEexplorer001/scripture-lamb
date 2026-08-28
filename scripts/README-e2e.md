# E2E 回归基线(P2)

真·端到端回归:**真 Ollama + 真 WebSocket + 真 STT/TTS**,断因果链(不是只判连接成功)。
与 `pytest`(142 打桩单测)**并存**:单测快、跑每次改动;E2E 慢、跑里程碑边界。

对应设计:`docs/superpowers/specs/2026-08-28-e2e-regression-baseline-design.md`,架构位置见 `docs/ARCHITECTURE.md` §8。

## 跑

```bash
./.venv/bin/python scripts/e2e_regression.py            # 全跑
./.venv/bin/python scripts/e2e_regression.py --only S3  # 只跑一条
```

任一场景红 → 退出码 1;全绿(含 SKIP)→ 0。

## 要什么环境

- Ollama 在跑,且已拉 `qwen2.5:7b` + `bge-m3`(`ollama list` 确认)。
- 圣经索引已建(`data/cuv_emb.npy` + `data/cuv_meta.json`;缺则首跑自动建,慢)。
- STT:`whisper-cli` + `data/models/ggml-small.bin`(缺 → S6 自动 SKIP)。
- TTS:默认 `say`(本机自带,确定、不依赖外网)。要 E2E 验 edge 神经嗓音:`TTS_BACKEND=edge ...`。

## 场景

| # | 覆盖 | 断言(因果) |
|---|---|---|
| S1 | 经文直查 | `say.refs` 命中 John 3:16(直查,不依赖 LLM 随机) |
| S2 | 归一化 | 繁体书名 + 中文数字章节 → 同一节 |
| S3 | TTS 真出声 | `say.audio` 解码为有效音频(RIFF/MP3 魔数 + 长度) |
| S4 | 短期记忆 | 同连接第二轮记起第一轮的名字 |
| S5 | 长期记忆 | **新连接**跨会话召回(共享 MemoryStore) |
| S6 | STT 往返 | TTS 合成 → 上行 → `heard` 与原句宽松匹配(Jaccard≥0.5,容同音字) |
| S7 | 主动说话【关】 | 窗口内主动动作≥1 且**主动说话=0**(硬保证) |
| S8 | 主动说话【开】 | 窗口内≥1 条主动说话 |
| S9 | 倾听不插话 | **P3 落地后打开**(现 SKIP);倾听期主动被抑制 |

## 预期耗时

全跑约 **3–4 分钟**(真 7b + 真 STT)。S5/S6/S8 最慢(多轮 LLM / whisper / 主动生成)。

## 铁律

- **动手改任何现有流程前先跑一遍钉住绿基线**,改完回归。
- 抓到真 bug → 单独记录、单独修、单独提交,**不混进 harness**。
- 别 vacuous pass:断具体内容(名字/魔数/refs),别只判"非空/200";跨会话必用新连接。
