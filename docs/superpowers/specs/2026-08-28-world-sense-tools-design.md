# 世界感知泛化 · 设计(M-世界感知)

> 对着 `docs/ARCHITECTURE.md` §2 L4 认知 + §0 原则1(大脑本地)走。
> 日期:2026-08-28 · 状态:待评审

## 目标(一句话)

`world.py` 从只查天气 → 大脑经 **LLM 工具调用**「上网查任何事」(指数/新闻/天气…),
`WORLD_SENSE` 开关控制;**大脑本体仍本地**(qwen2.5 在本机),只 `web_search` 这步数据抓取联网。

## 已拍板 / 已去风险

- 机制 = **Ollama 原生工具调用**(实测:qwen2.5:7b 正确返回 `web_search` 的 tool_call)。MCP 留后续可插工具源。
- 搜索后端 = **keyless,可插拔**。⚠️实测网络现实:**DDG 从本机出不去(代理也 000);Bing `cn.bing.com` 直连可达**。
  故默认 **Bing(直连绕代理)**,DDG/Tavily/SearXNG 作 `SEARCH_BACKEND` 可插拔选项。
- ⚠️Bing HTML 抓取**脆**(结构会变;相关性偶尔差,如把"标普500"分词成"标"字典结果)→ 解析抽成纯函数可测;质量后续可切 keyed API(Tavily)。

## 三块

### 1. `client.py`:带工具的 chat

- 新 `chat_full(messages, tools=None, model=None)` → 返回**完整 message dict**(含 `content` 与 `tool_calls`)。
- 旧 `chat()`(返回纯 content)**保留不变**(向后兼容;现有调用/测试零改动)。

### 2. `world.py`:泛化出 `web_search`

- `web_search(query, k=4)` → 按 `SEARCH_BACKEND`(默认 `bing`)取结果,返回**给模型读的文本片段串**。
  - `_bing`:`cn.bing.com` **直连(绕本地代理**,build_opener(ProxyHandler({})));解析 `<li class="b_algo"...>` 块 → 标题 + `b_caption` 片段。
  - `_parse_bing(html)` 抽成**纯函数**(喂 HTML → 结果列表)→ 可用固定片段单测,不联网。
- `tools_enabled()` = `WORLD_SENSE` 开关(关 → 无工具,纯本地,现状)。
- `run_tool(name, args)` 分发(目前只 `web_search`);保留 `now_weather` 作 `_world_ctx` 的时间+天气环境注入(与工具并存)。

### 3. `app.py`:工具调用环(L4)

- `_chat_with_tools(messages)`:关 → `chat(messages)`(纯);开 → 有界循环(≤3 轮):
  `chat_full(msgs, tools=[WEB_SEARCH])` → 有 `tool_calls` 则逐个 `world.run_tool` 执行、把结果作 `role:"tool"` 消息追加、再问;无 tool_calls → 返回 content。超轮 → 收尾纯答一次。
- faith/life/professional 三条 LLM 路径改走 `_chat_with_tools`;crisis 硬兜底不变(不经模型)。
- **循环逻辑可注入**(chat_full/run_tool 可打桩)→ 可测执行流,不依赖真 Ollama。

## 接地纪律(复用现有)

人设已有"禁编造/禁编天气"。工具**开**时:据搜索结果作答;搜不到就老实说"没查到",不硬编。工具**关**时:不谈实时外部世界(现状)。

## 不做(YAGNI)

- MCP client 基建 —— 后续可插工具源。
- 多工具(计算器/日历…)—— 先 `web_search` 一个。
- keyed API / SearXNG —— 接口留好,`SEARCH_BACKEND` 可切;先 Bing keyless。
- 抓正文全文 —— 只用搜索结果片段(够模型作答)。

## 测试

- **纯解析单测**:`_parse_bing(<造的 b_algo HTML>)` → 抽出标题+片段;空/异常 HTML → 空列表不崩。
- **开关单测**:`tools_enabled()` 随 WORLD_SENSE。
- **工具环单测**(打桩 chat_full/run_tool):①模型不调工具 → 直接返回;②调一次工具 → 执行+喂回+二次作答;③反复调 → ≤3 轮有界收尾。
- **client.chat_full**:打桩 post → 返回带 tool_calls 的 message。
- **集成/真栈**:真 Ollama 工具环 + 打桩 web_search(计数)→ 证"开关开时模型真的调了工具且据结果答";加 E2E S10(WORLD_SENSE 开,问时事 → 断工具被调用/答非拒答)。
- **回归**:176 单测 + 9 E2E 全绿;WORLD_SENSE 关时行为与现状一致。

## 验收

- `WORLD_SENSE=1` 问"标普500最新点位/今天新闻",大脑**真调 web_search**并据结果作答(真机 demo)。
- `WORLD_SENSE=0` 一键回纯本地(不谈实时世界)。
- 搜索后端可 `SEARCH_BACKEND` 切换;Bing 脆但能用,质量不足可换 keyed API。
