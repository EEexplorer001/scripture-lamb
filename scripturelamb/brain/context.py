# 会话对象(短期记忆)。纯逻辑,无模型依赖。
# 是长期记忆/人格将来要插的那根梁:后续可在此挂 memory 句柄、persona 等字段。

DEFAULT_MAX_TURNS = 12   # 最近 12 条(约 6 轮),按轮数截断;token 级截断留后续


class Context:
    def __init__(self, max_turns=DEFAULT_MAX_TURNS):
        self.max_turns = max_turns
        self._turns = []   # [{"role":"user"/"assistant","content":str}]

    def add_user(self, text):
        self._turns.append({"role": "user", "content": text})

    def add_assistant(self, text):
        self._turns.append({"role": "assistant", "content": text})

    def history(self, max_turns=None):
        n = self.max_turns if max_turns is None else max_turns
        return self._turns[-n:] if n else []
