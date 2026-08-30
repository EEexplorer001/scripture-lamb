# 🐑 读经同伴 (Scripture Lamb) — M0

本地新教圣经问答脑。全本地运行(Ollama + 和合本 RAG),**不依赖任何云 API**。
是「桌面小羊读经同伴机器人」的第一步(M0:大脑)。

## 🍎 给朋友:Mac 一键安装

不想碰命令行也能用。装好 Ollama、模型、依赖、索引全自动:

```bash
git clone https://github.com/EEexplorer001/scripture-lamb.git
cd scripture-lamb
./setup.command          # 或在访达里双击 setup.command
```

> 从网上下载来的 `.command` 首次被 Gatekeeper 拦时:右键 →「打开」一次即可。

装完**双击 `启动读经小羊.command`**,浏览器会自动打开小羊的脸(http://127.0.0.1:8800)。
基础版打字聊天、它出声即可用;想**对它说话**(语音输入)在安装时选 `y` 装 sox+whisper(选装,不装不影响)。
排障自检(只报状态、不改动):`./setup.command --check`。


## 依赖
- [Ollama](https://ollama.com)(跑 LLM + embedding)
- Python 3 + numpy

## 一次性准备
```bash
# 1. 启动 ollama 服务
ollama serve            # 或安装后它自动常驻

# 2. 拉模型(约 9GB,国内请开代理)
ollama pull qwen2.5:14b   # 问答模型(24GB 内存建议 14b;想更快用 qwen2.5:7b)
ollama pull bge-m3        # 中文向量模型

# 3. 放入《和合本》数据到 data/cuv.json
#    格式:[{"book":"约翰福音","chapter":3,"verse":16,"text":"神爱世人..."}, ...]

# 4. Python 依赖
python3 -m venv .venv && ./.venv/bin/pip install numpy
```

## 运行
```bash
./.venv/bin/python rag_qa.py
# 首次会对全本圣经做一次 embedding 并缓存到 data/,之后秒开
```

## 可调(环境变量)
- `CHAT_MODEL`(默认 qwen2.5:14b)、`EMBED_MODEL`(默认 bge-m3)、`TOP_K`(默认 6)

## 神学护栏(写在 SYSTEM_PROMPT)
- 只据和合本(新教66卷)作答、**必引出处、不编经文**;
- 自认是"同伴小羊",**不是牧师、不越位**;牧养性问题引导去教会/牧师。

## 四种应答模式(伙伴模式)
输入会先路由再作答,语气/护栏各不同:
- 🆘 crisis 危机:关键词硬兜底,给求助热线并引导找真人(不经模型现编)。
- 📖 faith 信仰/经文:严格 RAG,必引出处、不编造。
- 🌿 life 生活/闲聊:像朋友一样自然回答,信仰点到为止。
- ⚖️ professional 法/医/财:给常识 + 提醒咨询持牌专业人士。

## 大脑 app(M1:给机器人身体供智能)
大脑 app 起一个 WebSocket 服务,机器人身体连上来收发语音/情绪/回答(全本地)。
```bash
# ⭐ 桌面单机:一键起大脑+身体+脸(一个命令,Ctrl+C 一起关)
./.venv/bin/python run.py
# 然后浏览器打开 http://127.0.0.1:8800
```
> 脑身分离是架构(真机器人上大脑在 Mac/Jetson、身体在树莓派,各自启动);`run.py` 只是桌面单机把两个进程一起拉起,方便。要分开起(或跑在两台机器)也行:
```bash
# 终端 A:起大脑(可在另一台机器)
CHAT_MODEL=qwen2.5:7b ./.venv/bin/python -m scripturelamb.brain.server
# 终端 B(图形界面 · 推荐):身体枢纽 + 小羊的脸,浏览器 http://127.0.0.1:8800
#   连另一台机器的大脑:  ./.venv/bin/python tools/body_server.py ws://<大脑IP>:8799
./.venv/bin/python tools/body_server.py
# 或 终端 B(纯命令行):免提续听,直接说话即可,也能打字
./.venv/bin/python tools/mock_body.py
```
**图形界面**(`body_server` + `web/`):浏览器里看小羊的**脸**随情绪/状态(倾听/思考/说话)变化、
聊天与经文、主动消息、离线降级横幅;语音免提由身体端(Python)采集播放。底部 🎤/🔊 开关随时开关采集/出声;
**⚙️ 设置面板**实时改活跃度/主动说话/世界模式/语音指令(热更新,不重启)。开**语音指令**后可对它说
"发个开心的声音 / 做个点头",大脑经工具调用把动作/声音**解耦触发**(仿 Reachy,非 RL)。
这套前端**同时就是将来机器人的"屏幕脸"**。设计见 `docs/superpowers/specs/2026-08-28-web-ui-design.md`。
回复**流式**逐字出现(首字约数秒即到,不再干等整段;`say_delta`/`say_done` 协议)。
⚠️语音识别(STT)目前仍是整段(whisper-cli 批处理);流式 STT 属后续(需 whisper-stream/分块)。
**语音**:身体端(`scripturelamb/body/`)用 `sox` 免提采集 + VAD 自动断句(替代死板 5 秒)+ 半双工
(它说话时静音麦克风防自听);大脑侧 STT 走 whisper.cpp、TTS 默认 edge 神经嗓音(离线自动回退本地 `say`)。
装好 `sox` / `whisper-cli`(+ 模型 `data/models/ggml-small.bin`)即启用。协议(含 `listening` 信号)见
`docs/superpowers/specs/2026-08-28-perception-listening-design.md`。

**声音身份**:小羊有自己的嗓子 —— 说话声升调(`VOICE_PITCH`)+ 程序合成的可爱非语言小声音
(`body/sound.py`,挂到主动动作/idle),是同一个小生物。听一听:`./.venv/bin/python scripts/play_sounds.py`。

**离线不失能(降级本地脑)**:连不上大脑(主脑关/WiFi 断)时,身体自动进本地陪伴模式——
经文直查(`念约翰3:16` 无需模型)、问候/安慰模板、优雅兜底,并本地 `say` 出声;主脑恢复自动切回。
见 `docs/superpowers/specs/2026-08-28-degraded-local-brain-design.md`。

### 旋钮(环境变量)
- `MEMORY_MAX_TURNS`(短期记忆轮数,默认 12)、`OLLAMA_NUM_CTX`(上下文 token,默认 8192)
- `PROACTIVE_ACTIVITY`(0~1 活跃度,默认 0.3;越高越爱主动、越少发呆)
- `PROACTIVE_SPEECH`(默认 1;设 `0`=**只主动做动作、绝不主动说话**)
- `PROACTIVE_THRESHOLD_S`(静默多久才考虑主动,默认 180)
- `WORLD_SENSE`(默认 0/纯本地;设 `1` 开**世界感知**:大脑可用 `web_search` 工具上网查任何事——股指/天气/新闻/事实,LLM 工具调用,大脑本体仍本地)。天气环境注入另需 `WORLD_LAT`/`WORLD_LON`。
- `SEARCH_BACKEND`(默认 `bing` = **本地区域自适应搜索**,无 key、无服务器:先直连国际 Bing(美区/开放网络直接就好),拿不到再自动试墙内常见本地代理端口(Clash 7897/7890、V2Ray 1087…),全程本地。墙内**完全无代理**者够不到国际结果 → 老实说"没查到"(GFW 硬限,非 bug)。可用 `SEARCH_PROXY_PORTS` 覆盖探测端口)。可选后端:`service`(填 `SEARCH_SERVICE_URL` 走自建搜索服务)/ `tavily`(填 `TAVILY_API_KEY`)
- `TTS_BACKEND`(默认 `edge` 神经嗓音,离线回退 `say`;可设 `say`/`piper`)、`EDGE_VOICE`(默认 `zh-CN-XiaoxiaoNeural`)
- `VOICE_PITCH`(说话升调 cents,默认 `320` 让嗓音可爱、与合成小声音同一小生物;`0`=原声。需 sox)、`IDLE_SOUND`(默认 0;设 `1`=idle 偶发它自己的小 noise)
- `NUM_PREDICT`(回复最大 token,默认 220 防啰嗦)、`TEMPERATURE`(默认 0.9)—— 两者也可在页面⚙️设置里实时滑动
- `VAD_START`(免提起录灵敏度,默认 `4%`,吵就再调高)、`MIN_UTTER_BYTES`(最小有效话长,默认 12000≈0.35s,滤杂音误触发)
- `VAD_START`(免提起录灵敏度,默认 `2%`;吵就调高如 `4%`)、`VAD_STOP_S`(停多久算说完,默认 `1.0`)、`LISTEN_MAX_S`(单段话上限/看门狗,默认 15)
- 消息带 `origin`:`proactive`(主动)/ `reply`(回复),身体端可据此区分。

## 测试
```bash
./.venv/bin/pytest -m "not integration"   # 纯逻辑,秒过,不需 Ollama
./.venv/bin/pytest -m integration         # 分类器/服务端到端,需本地 Ollama
```

## 路线(后续里程碑)
M1 桌面体(屏+语音) → M2 移动 → M3 抓取 → M4 整合。详见
`~/Documents/knowledge/christian-scripture-robot/`。
