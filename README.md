# 🐑 读经同伴 (Scripture Lamb) — M0

本地新教圣经问答脑。全本地运行(Ollama + 和合本 RAG),**不依赖任何云 API**。
是「桌面小羊读经同伴机器人」的第一步(M0:大脑)。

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

## 测试
```bash
./.venv/bin/pytest -m "not integration"   # 纯逻辑,秒过,不需 Ollama
./.venv/bin/pytest -m integration         # 分类器等,需本地 Ollama
```

## 路线(后续里程碑)
M1 桌面体(屏+语音) → M2 移动 → M3 抓取 → M4 整合。详见
`~/Documents/knowledge/christian-scripture-robot/`。
