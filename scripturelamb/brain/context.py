# 会话对象(短期记忆)。纯逻辑,无模型依赖。
# 是长期记忆/人格将来要插的那根梁:后续可在此挂 memory 句柄、persona 等字段。
import os

DEFAULT_MAX_TURNS = 12   # 最近 12 条(约 6 轮),按轮数截断;token 级截断留后续


def _default_max_turns():
    # 可调:环境变量 MEMORY_MAX_TURNS 覆盖默认值(非法值则回退默认)
    try:
        return int(os.environ.get("MEMORY_MAX_TURNS", DEFAULT_MAX_TURNS))
    except ValueError:
        return DEFAULT_MAX_TURNS


class Context:
    def __init__(self, max_turns=None, memory=None, allow_speech=True):
        self.max_turns = _default_max_turns() if max_turns is None else max_turns
        self.memory = memory          # 可选:MemoryStore(长期记忆);None=只有短期
        self.allow_speech = allow_speech   # 主动说话开关(关=连问候也只做动作、不说话)
        self._turns = []   # [{"role":"user"/"assistant","content":str}]

    def add_user(self, text):
        self._turns.append({"role": "user", "content": text})

    def add_assistant(self, text):
        self._turns.append({"role": "assistant", "content": text})

    def history(self, max_turns=None):
        n = self.max_turns if max_turns is None else max_turns
        return self._turns[-n:] if n else []
