# answer 编排(路由 → 四处理器)+ 交互式 REPL
import urllib.error
from .client import chat, chat_full, chat_stream
from . import router, index, prompts
from .brain import world, commands as commands_mod


# 全局表达要求:简短 + 只在相关时引经文(修 #3 啰嗦、#11 乱塞无关经文)
_STYLE = ("\n\n【表达要求】回复简短自然,通常一到三句;别铺陈、别重复。"
          "经文只在与当下**真正相关**(信仰/安慰语境)时才轻引一句;"
          "查资料、闲聊、事实类问题**不要**硬塞经文。")

_TOOL_HINT_SYS = "\n\n【联网工具】你有 web_search,可上网查实时/外部信息(股指、天气、新闻、事实等)。"
# 实测:只加在 system 里 7B 不理会;必须追加到 user 尾部(高权重位)才可靠触发工具调用。
_TOOL_HINT_USER = ("\n\n(若这需要实时/外部数据、或你不确定,请**先调用 web_search 查证再答**,"
                   "别凭记忆编数字。**只根据工具返回的真实结果作答**;"
                   "禁止输出'再次调用/稍等我回来/[查询结果]'这类话;真查不到就直接说没查到,别编。)")

# 动作/声音指令场景:必调工具 + 做完极简回应(修 #1 啰嗦、#4 "发个声音"不调工具)
_CMD_HINT = ("\n\n【动作/声音指令】用户说'做个动作'就调 do_gesture;说'发个声音/叫一声/哼一个'"
             "就**必须调 play_sound**(没指定情绪就 name='random')。调用后只需极简回应"
             "(如'好~'),绝不长篇大论。")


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


def _with_cmd_hint(messages):
    msgs = [dict(m) for m in messages]
    if msgs and msgs[0].get("role") == "system":
        msgs[0]["content"] = msgs[0]["content"] + _CMD_HINT
    return msgs


def _chat_with_tools(messages, max_rounds=3, commands=None):
    # 工具环:web_search(world_sense 开)查实时信息 + 表达指令(语音指令开)play_sound/do_gesture。
    # 两者都关 → 纯本地 chat(默认路径,单测不受影响)。指令被调 → 追加到 commands 出参(与语音解耦)。
    use_web = world.tools_enabled()
    use_cmd = commands_mod.enabled()
    if not use_web and not use_cmd:
        return chat(messages)
    tools = (list(commands_mod.COMMAND_TOOLS) if use_cmd else []) + \
            ([world.WEB_SEARCH_TOOL] if use_web else [])
    if use_web:
        messages = _with_tool_hint(messages)       # 搜索需提示;指令工具靠用户明确要求触发
    if use_cmd:
        messages = _with_cmd_hint(messages)        # 做动作/发声后极简回应(#1)
    for _ in range(max_rounds):
        msg = chat_full(messages, tools=tools)
        calls = msg.get("tool_calls")
        if not calls:
            return msg.get("content", "")
        messages.append(msg)                       # 助手带 tool_calls 的消息
        for c in calls:
            fn = c.get("function", {})
            nm, a = fn.get("name", ""), fn.get("arguments", {})
            if nm in commands_mod.COMMAND_NAMES:
                cmd = commands_mod.run_command(nm, a)
                if cmd is not None and commands is not None:
                    commands.append(cmd)           # 收集指令,交 orchestrator 变下行
                result = "已执行"
            else:
                result = world.run_tool(nm, a)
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
    system = system + _STYLE                       # 简短 + 只在相关时引经文
    return [{"role": "system", "content": system},
            *(history or []),
            {"role": "user", "content": user}]


def answer(query, E, verses, history=None, memories=None, time_ctx=None, commands=None):
    # commands:可选出参(list),语音指令(play_sound/do_gesture)被触发时收集,供 orchestrator 变下行。
    # 1) 危机硬兜底(不经模型)
    if router.crisis_gate(query):
        return prompts.build_crisis_response(), "crisis", []
    # 2) 其余三类交 LLM 分类
    mode = router.classify(query)
    if mode == "professional":
        text = _chat_with_tools(_msgs(prompts.PROFESSIONAL_SYSTEM, history,
                                      prompts.build_professional_prompt(query), memories, time_ctx),
                                commands=commands)
        return text, "professional", []
    if mode == "faith":
        ref_hits = index.lookup_refs(query, verses)
        sem_hits = index.retrieve(query, E, verses)
        grounding = index.merge_hits(ref_hits, sem_hits)          # 喂模型接地(含语义检索)
        display = index.merge_hits(ref_hits, [])                  # 展示"参考经文"只用直查命中(#7 不塞一堆无关)
        text = _chat_with_tools(_msgs(prompts.FAITH_SYSTEM, history,
                                      prompts.build_faith_prompt(query, grounding), memories, time_ctx),
                                commands=commands)
        return text, "faith", display
    # life:轻量检索,经文仅作可选安慰,不列入展示
    sem_hits = index.retrieve(query, E, verses, k=3)
    text = _chat_with_tools(_msgs(prompts.LIFE_SYSTEM, history,
                                  prompts.build_life_prompt(query, sem_hits), memories, time_ctx),
                            commands=commands)
    return text, "life", []


def answer_stream(query, E, verses, history=None, memories=None, time_ctx=None, commands=None):
    # 流式版:路由/检索(同步)→ 返回 (mode, hits, token_gen)。token_gen 逐段 yield 文本增量。
    # 工具路径(world_sense/voice_commands 开)不流式,token_gen 一次性给整段。
    if router.crisis_gate(query):
        return "crisis", [], iter([prompts.build_crisis_response()])
    mode = router.classify(query)
    if mode == "faith":
        ref_hits = index.lookup_refs(query, verses)
        sem_hits = index.retrieve(query, E, verses)
        grounding = index.merge_hits(ref_hits, sem_hits)          # 喂模型接地
        hits = index.merge_hits(ref_hits, [])                     # 展示只用直查命中(#7)
        msgs = _msgs(prompts.FAITH_SYSTEM, history, prompts.build_faith_prompt(query, grounding),
                     memories, time_ctx)
    elif mode == "professional":
        hits = []
        msgs = _msgs(prompts.PROFESSIONAL_SYSTEM, history,
                     prompts.build_professional_prompt(query), memories, time_ctx)
    else:
        mode, hits = "life", []
        sem_hits = index.retrieve(query, E, verses, k=3)
        msgs = _msgs(prompts.LIFE_SYSTEM, history, prompts.build_life_prompt(query, sem_hits),
                     memories, time_ctx)
    if world.tools_enabled() or commands_mod.enabled():
        return mode, hits, iter([_chat_with_tools(msgs, commands=commands)])   # 工具路径:整段
    return mode, hits, chat_stream(msgs)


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
