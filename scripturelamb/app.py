# answer 编排(路由 → 四处理器)+ 交互式 REPL
import urllib.error
from .client import chat, chat_full
from . import router, index, prompts
from .brain import world


_TOOL_HINT_SYS = "\n\n【联网工具】你有 web_search,可上网查实时/外部信息(股指、天气、新闻、事实等)。"
# 实测:只加在 system 里 7B 不理会;必须追加到 user 尾部(高权重位)才可靠触发工具调用。
_TOOL_HINT_USER = ("\n\n(若这需要实时/外部数据、或你不确定,请**先调用 web_search 查证再答**,"
                   "别凭记忆编数字;确实搜不到再老实说明。)")


def _with_tool_hint(messages):
    # 提示模型用 web_search。system 设背景 + user 尾部下决定性指令(否则 7B 常自答"没有实时数据"不调工具)。
    msgs = [dict(m) for m in messages]
    if msgs and msgs[0].get("role") == "system":
        msgs[0]["content"] = msgs[0]["content"] + _TOOL_HINT_SYS
    for m in reversed(msgs):
        if m.get("role") == "user":
            m["content"] = m["content"] + _TOOL_HINT_USER
            break
    return msgs


def _chat_with_tools(messages, max_rounds=3):
    # WORLD_SENSE 关 → 纯本地 chat(现状)。开 → 工具调用环:模型可调 web_search 查实时信息,
    # 执行后把结果喂回再问,有界(≤max_rounds)防打转。据搜索结果作答,搜不到老实说(接地纪律)。
    if not world.tools_enabled():
        return chat(messages)
    messages = _with_tool_hint(messages)
    tools = [world.WEB_SEARCH_TOOL]
    for _ in range(max_rounds):
        msg = chat_full(messages, tools=tools)
        calls = msg.get("tool_calls")
        if not calls:
            return msg.get("content", "")
        messages.append(msg)                       # 助手带 tool_calls 的消息
        for c in calls:
            fn = c.get("function", {})
            result = world.run_tool(fn.get("name", ""), fn.get("arguments", {}))
            messages.append({"role": "tool", "content": result})
    return chat_full(messages).get("content", "") or chat(messages)   # 超轮:收尾纯答


def _msgs(system, history, user, memories=None, time_ctx=None):
    # 消息 = (system + 时间 + 长期记忆) + 短期会话历史 + 当前 user。
    # 各注入项为空时等价单轮(向后兼容)。
    if time_ctx:
        system = system + f"\n\n【当前时间】{time_ctx}"
    if memories:
        system = (system + "\n\n【关于对方你已知道(据其亲口所说;以对方当下所说为准)】\n"
                  + "\n".join(f"- {m}" for m in memories))
    return [{"role": "system", "content": system},
            *(history or []),
            {"role": "user", "content": user}]


def answer(query, E, verses, history=None, memories=None, time_ctx=None):
    # 1) 危机硬兜底(不经模型)
    if router.crisis_gate(query):
        return prompts.build_crisis_response(), "crisis", []
    # 2) 其余三类交 LLM 分类
    mode = router.classify(query)
    if mode == "professional":
        text = _chat_with_tools(_msgs(prompts.PROFESSIONAL_SYSTEM, history,
                                      prompts.build_professional_prompt(query), memories, time_ctx))
        return text, "professional", []
    if mode == "faith":
        ref_hits = index.lookup_refs(query, verses)
        sem_hits = index.retrieve(query, E, verses)
        hits = index.merge_hits(ref_hits, sem_hits)
        text = _chat_with_tools(_msgs(prompts.FAITH_SYSTEM, history,
                                      prompts.build_faith_prompt(query, hits), memories, time_ctx))
        return text, "faith", hits
    # life:轻量检索,经文仅作可选安慰,不列入展示
    sem_hits = index.retrieve(query, E, verses, k=3)
    text = _chat_with_tools(_msgs(prompts.LIFE_SYSTEM, history,
                                  prompts.build_life_prompt(query, sem_hits), memories, time_ctx))
    return text, "life", []


_TAG = {"crisis": "🆘", "faith": "📖", "life": "🌿", "professional": "⚖️"}


def main():
    E, verses = index.load_index()
    print("🐑 读经同伴已就绪。输入问题(:q 退出)")
    while True:
        try:
            q = input("\n你:").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q in (":q", "quit", "exit"):
            break
        if not q:
            continue
        try:
            ans, mode, hits = answer(q, E, verses)
        except urllib.error.URLError as e:
            print(f"[连不上 Ollama:请确认已运行 `ollama serve` 且已拉取模型] {e}")
            continue
        print(f"\n{_TAG.get(mode, '🐑')} [{mode}] {ans}")
        if hits:
            print("\n  ── 参考经文 ──")
            for ref, _, s in hits:
                print(f"   {ref}  (相似度 {s:.2f})")
