# answer 编排(路由 → 四处理器)+ 交互式 REPL
import urllib.error
from .client import chat
from . import router, index, prompts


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
        text = chat(_msgs(prompts.PROFESSIONAL_SYSTEM, history,
                          prompts.build_professional_prompt(query), memories, time_ctx))
        return text, "professional", []
    if mode == "faith":
        ref_hits = index.lookup_refs(query, verses)
        sem_hits = index.retrieve(query, E, verses)
        hits = index.merge_hits(ref_hits, sem_hits)
        text = chat(_msgs(prompts.FAITH_SYSTEM, history,
                          prompts.build_faith_prompt(query, hits), memories, time_ctx))
        return text, "faith", hits
    # life:轻量检索,经文仅作可选安慰,不列入展示
    sem_hits = index.retrieve(query, E, verses, k=3)
    text = chat(_msgs(prompts.LIFE_SYSTEM, history,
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
