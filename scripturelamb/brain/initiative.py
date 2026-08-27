# 主动(L7):让小羊连上时先开口,结合"已知的关于对方的事 + 当前时间"。
from ..client import chat

_GREET_SYSTEM = (
    "你是「🐑 读经同伴」小羊。请【主动、温暖】地跟对方打个招呼,一两句即可。"
    "可以自然地结合你已知道的关于对方的事、以及当前时间(如早晚问候);"
    "别生硬罗列信息,也【不要编造】对方没说过的事。用中文。"
)


def greeting(memories, time_ctx=""):
    facts = "\n".join(f"- {m}" for m in (memories or [])) or "(暂时还不了解对方)"
    try:
        return chat([{"role": "system", "content": _GREET_SYSTEM},
                     {"role": "user",
                      "content": f"{time_ctx}\n你已知道关于对方:\n{facts}\n请主动开口打个招呼。"}])
    except Exception:
        return "🐑 你好呀,我在呢。"
